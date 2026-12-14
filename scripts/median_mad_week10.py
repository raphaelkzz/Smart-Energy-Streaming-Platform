"""Fit train-only contextual thresholds, select on validation, lock, then test.

No training or selection command evaluates test. Every run uses an exclusive new
directory; evaluation verifies hashes of the frozen model, config and source.
"""
import argparse
import csv
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from plan_replay_week04 import ROOT, digest, encoded

PROTOCOL=ROOT/'research/week10/protocol.json'
SOURCE=ROOT/'artifacts/week03/uci_2014_h1_20meters.csv'
LABELED=ROOT/'artifacts/week09/uci_labeled.csv'


def write_json(path,value):
    with path.open('xb') as f: f.write(encoded(value))


def read_split(path,split):
    with path.open(encoding='utf-8',newline='') as f:
        return [r for r in csv.DictReader(f) if r['split']==split]


def stats(values):
    median=statistics.median(values)
    return {'n':len(values),'median':str(median),'mad':str(statistics.median(abs(v-median) for v in values))}


def fit(rows):
    meters=defaultdict(list);hours=defaultdict(list);used=0
    for r in rows:
        if r['split']!='train' or r['source_day_quality']!='regular': continue
        p=Decimal(r['power_kw'])
        if not p.is_finite() or p<0: raise ValueError('Invalid train power')
        hour=datetime.fromisoformat(r['source_local_time']).hour
        meters[r['meter_id']].append(p);hours[f"{r['meter_id']}|{hour:02d}"].append(p);used+=1
    return {'training_rows':used,'meters':{k:stats(v) for k,v in sorted(meters.items())},
            'hours':{k:stats(v) for k,v in sorted(hours.items())}}


def predict(model,cfg,k,row):
    if row.get('source_day_quality')!='regular': return None,None,'excluded_dst'
    try:
        power=Decimal(row['power_kw']);hour=datetime.fromisoformat(row['source_local_time']).hour
        if not power.is_finite() or power<0: return None,None,'invalid'
    except (ValueError,KeyError,ArithmeticError): return None,None,'invalid'
    meter=model['meters'].get(row['meter_id'])
    if meter is None or meter['n']<cfg['min_samples']: return None,None,'insufficient_history'
    group=model['hours'].get(f"{row['meter_id']}|{hour:02d}")
    status='hourly'
    if group is None or group['n']<cfg['min_samples']: group=meter;status='meter_fallback'
    median=Decimal(group['median']);mad=Decimal(group['mad'])
    if mad==0:
        mad=Decimal(meter['mad']);status+=':zero_mad_meter_scale'
    raw_scale=Decimal(cfg['mad_scale'])*mad
    floor=max(Decimal(cfg['scale_floor_kw']),abs(median)*Decimal(cfg['scale_floor_median_fraction']))
    scale=max(raw_scale,floor)
    if raw_scale<floor: status+=':scale_floor'
    threshold=median+Decimal(k)*scale
    return power>threshold or power==0,str(threshold),status


def fixed(row):
    p=Decimal(row['power_kw'])
    return p>=50 or p==0


def segments(rows,flags,ids=None):
    result=[];start=None;previous=None
    for i in range(len(rows)+1):
        active=i<len(rows) and flags[i]
        stamp=datetime.fromisoformat(rows[i]['source_local_time']) if i<len(rows) else None
        gap=start is not None and active and (stamp-previous!=timedelta(minutes=15) or (ids is not None and ids[i]!=ids[i-1]))
        if start is not None and (not active or gap): result.append((start,i));start=None
        if active and start is None: start=i
        previous=stamp
    return result


def metrics(rows,alarms,iou_threshold=.1):
    if len(rows)!=len(alarms): raise ValueError('Prediction length mismatch')
    by_meter=defaultdict(list)
    for r,a in zip(rows,alarms): by_meter[r['meter_id']].append((r,a))
    tp=fp=fn=exposure=covered=eligible_n=et=ep=em=0;delays=[];per_type=defaultdict(Counter)
    for meter,pairs in sorted(by_meter.items()):
        pairs.sort(key=lambda x:x[0]['source_local_time']);rs=[r for r,_ in pairs]
        eligible=[r['source_day_quality']=='regular' for r in rs]
        flags=[bool(a) and ok for (_,a),ok in zip(pairs,eligible)]
        labels=[bool(r['injected_event_id']) and ok for r,ok in zip(rs,eligible)]
        for (r,a),y,ok in zip(pairs,labels,eligible):
            if not ok: continue
            eligible_n+=1;covered+=a is not None;exposure+=not y
            tp+=bool(a) and y;fp+=bool(a) and not y;fn+=not bool(a) and y
            if y: per_type[r['anomaly_type']]['positive_points']+=1;per_type[r['anomaly_type']]['tp']+=bool(a)
        truth=segments(rs,labels,[r['injected_event_id'] for r in rs]);pred=segments(rs,flags)
        et+=len(truth);ep+=len(pred);candidates=[]
        for ti,(s,e) in enumerate(truth):
            first=next((i for i in range(s,e) if flags[i]),None)
            delays.append(None if first is None else (datetime.fromisoformat(rs[first]['source_local_time'])-datetime.fromisoformat(rs[s]['source_local_time'])).total_seconds()/60)
            for pi,(a,b) in enumerate(pred):
                overlap=max(0,min(e,b)-max(s,a));union=max(e,b)-min(s,a)
                iou=overlap/union
                if iou>=iou_threshold: candidates.append((-iou,ti,pi))
        used_t=set();used_p=set()
        for _,ti,pi in sorted(candidates):
            if ti not in used_t and pi not in used_p: used_t.add(ti);used_p.add(pi)
        em+=len(used_t)
    def score(t,p,n):
        return {'tp':t,'fp_under_injection_labels':p,'fn':n,'precision':t/(t+p) if t+p else None,
                'recall':t/(t+n) if t+n else None,'f1':2*t/(2*t+p+n) if 2*t+p+n else None}
    for v in per_type.values(): v['recall']=v['tp']/v['positive_points']
    return {'points':score(tp,fp,fn),'events':score(em,ep-em,et-em),'eligible_points':eligible_n,
            'covered_points':covered,'coverage':covered/eligible_n if eligible_n else None,
            'outside_injected_alert_points':fp,'outside_region_meter_days':exposure/96,
            'outside_alert_points_per_meter_day':fp/(exposure/96) if exposure else None,
            'detected_event_delay_minutes':[d for d in delays if d is not None],
            'events_with_no_alert_point':sum(d is None for d in delays),'by_anomaly_type':dict(per_type)}


def choose(candidates,baseline):
    qualified=[c for c in candidates if c['metrics']['events']['recall']>=baseline['events']['recall']]
    def key(c):
        m=c['metrics'];tail=(m['events']['f1'] or 0,m['points']['f1'] or 0,-m['outside_injected_alert_points'],c['k'])
        return tail if qualified else (m['events']['recall'] or 0,*tail)
    return max(qualified or candidates,key=key),bool(qualified)


def select(out):
    if out.exists(): raise FileExistsError('Use a new run directory; locks are never overwritten')
    week9=json.loads((ROOT/'research/week09/verification.json').read_text())
    if digest(SOURCE)!=week9['source_sha256'] or digest(LABELED)!=week9['labeled_sha256']: raise ValueError('Source checksum mismatch')
    cfg=json.loads(PROTOCOL.read_text());model=fit(read_split(SOURCE,'train'))
    rows=read_split(LABELED,'validation')
    baseline=metrics(rows,[fixed(r) for r in rows],cfg['event_iou_threshold']);candidates=[]
    for k in cfg['k_candidates']:
        predictions=[predict(model,cfg,k,r) for r in rows]
        candidates.append({'k':k,'metrics':metrics(rows,[p[0] for p in predictions],cfg['event_iou_threshold']),
                           'status_counts':dict(Counter(p[2] for p in predictions))})
    best,qualified=choose(candidates,baseline)
    out.mkdir(parents=True)
    write_json(out/'protocol.json',cfg);write_json(out/'model.json',model)
    write_json(out/'validation.json',{'split':'validation','baseline':baseline,'candidates':candidates})
    lock={'selected_k':best['k'],'validation_recall_constraint_met':qualified,'locked_at_utc':datetime.now(timezone.utc).isoformat(),
          'source_sha256':digest(SOURCE),'labeled_sha256':digest(LABELED),'script_sha256':digest(Path(__file__)),
          'hashes':{p:digest(out/p) for p in ['protocol.json','model.json','validation.json']},
          'fit_split':'train','selection_split':'validation','test_used_for_selection':False}
    write_json(out/'lock.json',lock)
    print(json.dumps({'selected_k':best['k'],'recall_constraint_met':qualified,'training_rows':model['training_rows'],
                      'groups':len(model['hours']),'validation':best['metrics']},indent=2))


def verify_lock(out):
    lock=json.loads((out/'lock.json').read_text())
    if any(digest(out/p)!=h for p,h in lock['hashes'].items()): raise ValueError('Frozen file checksum mismatch')
    if digest(SOURCE)!=lock['source_sha256'] or digest(LABELED)!=lock['labeled_sha256']: raise ValueError('Source changed after lock')
    if digest(Path(__file__))!=lock['script_sha256']: raise ValueError('Scoring code changed after lock')
    return lock


def evaluate_test(out):
    lock=verify_lock(out)
    if (out/'test.json').exists(): raise FileExistsError('Test result already exists; use verify for reproducibility')
    cfg=json.loads((out/'protocol.json').read_text());model=json.loads((out/'model.json').read_text())
    rows=read_split(LABELED,'test')
    if len(rows)!=cfg['minimum_test_rows']: raise ValueError('Unexpected test population')
    predictions=[predict(model,cfg,lock['selected_k'],r) for r in rows]
    baseline=metrics(rows,[fixed(r) for r in rows],cfg['event_iou_threshold'])
    result={'split':'test','rows':len(rows),'selected_k':lock['selected_k'],'lock_sha256':digest(out/'lock.json'),
            'baseline':baseline,'median_mad':metrics(rows,[p[0] for p in predictions],cfg['event_iou_threshold']),
            'status_counts':dict(Counter(p[2] for p in predictions))}
    dest=ROOT/'artifacts/week10'/out.name;dest.mkdir(parents=True,exist_ok=True)
    with (dest/'test_predictions.csv').open('x',newline='',encoding='utf-8') as f:
        writer=csv.writer(f,lineterminator='\n');writer.writerow(['meter_id','source_local_time','power_kw','injected_event_id','anomaly_type','fixed_alert','mad_alert','threshold_kw','status'])
        for r,(alarm,threshold,status) in zip(rows,predictions): writer.writerow([r['meter_id'],r['source_local_time'],r['power_kw'],r['injected_event_id'],r['anomaly_type'],int(fixed(r)),'' if alarm is None else int(alarm),threshold,status])
    result['predictions_path']=(dest/'test_predictions.csv').relative_to(ROOT).as_posix()
    result['predictions_sha256']=digest(ROOT/result['predictions_path'])
    write_json(out/'test.json',result);print(json.dumps(result,indent=2))


def verify(out):
    lock=verify_lock(out);cfg=json.loads((out/'protocol.json').read_text());saved=json.loads((out/'model.json').read_text())
    rebuilt=fit(read_split(SOURCE,'train'))
    if encoded(rebuilt)!=encoded(saved): raise AssertionError('Train model is not reproducible')
    validation=json.loads((out/'validation.json').read_text());best,qualified=choose(validation['candidates'],validation['baseline'])
    if best['k']!=lock['selected_k'] or qualified!=lock['validation_recall_constraint_met']: raise AssertionError('Selection mismatch')
    validation_rows=read_split(LABELED,'validation')
    for candidate in validation['candidates']:
        flags=[predict(saved,cfg,candidate['k'],r)[0] for r in validation_rows]
        if metrics(validation_rows,flags,cfg['event_iou_threshold'])!=candidate['metrics']: raise AssertionError('Validation rescore mismatch')
    test=json.loads((out/'test.json').read_text());rows=read_split(LABELED,'test')
    alarms=[predict(saved,cfg,lock['selected_k'],r)[0] for r in rows]
    if metrics(rows,alarms,cfg['event_iou_threshold'])!=test['median_mad']: raise AssertionError('Test replay mismatch')
    old=json.loads((ROOT/'research/week09/verification.json').read_text())
    for split,new in [('validation',validation['baseline']),('test',test['baseline'])]:
        for field in ['points','events','outside_injected_alert_points','outside_alert_points_per_meter_day','events_with_no_alert_point']:
            if new[field]!=old['splits'][split]['injected'][field]: raise AssertionError('Week9 baseline drift: '+field)
    if digest(ROOT/test['predictions_path'])!=test['predictions_sha256']: raise AssertionError('Prediction file changed')
    # Independently recount persisted predictions instead of trusting scorer totals.
    with (ROOT/test['predictions_path']).open(newline='',encoding='utf-8') as f: persisted=list(csv.DictReader(f))
    tp=sum(r['mad_alert']=='1' and bool(r['injected_event_id']) for r in persisted)
    fp=sum(r['mad_alert']=='1' and not r['injected_event_id'] for r in persisted)
    fn=sum(r['mad_alert']!='1' and bool(r['injected_event_id']) for r in persisted)
    score=test['median_mad']['points']
    if (tp,fp,fn)!=(score['tp'],score['fp_under_injection_labels'],score['fn']): raise AssertionError('Independent count mismatch')
    result={'pass':True,'model_rebuild_identical':True,'validation_rescore_identical':True,'test_rescore_identical':True,'week09_baseline_matches':True,
            'independent_point_counts':[tp,fp,fn],'lock_sha256':digest(out/'lock.json'),'test_sha256':digest(out/'test.json')}
    write_json(out/'verification.json',result);print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['select','test','verify']);p.add_argument('--run-dir',required=True)
    a=p.parse_args();out=Path(a.run_dir).resolve()
    {'select':select,'test':evaluate_test,'verify':verify}[a.command](out)
