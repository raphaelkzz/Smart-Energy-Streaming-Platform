"""Seeded injections on a UCI copy; fixed-threshold evaluation, never alter source/train.

Parameters are locked in research/week09/CONFIG.json before scoring test. The
low-load hour and amplitude scale are learned from eligible TRAIN only.
"""
import csv
import json
import random
import statistics
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from plan_replay_week04 import ROOT, digest, encoded, normalize, make_schedule, reference

OUT=ROOT/'artifacts/week09'


def intervals(flags):
    result=[];start=None
    for i,flag in enumerate([*flags,False]):
        if flag and start is None: start=i
        if not flag and start is not None:
            result.append((start,i));start=None
    return result


def evaluate(points, config):
    # No point-adjustment: an event match does not turn every point into a TP.
    tp=fp=fn=0;true_events=[];pred_events=[];matches=[];delay=[];outside=0;exposure=0
    by_meter=defaultdict(list)
    for row in points: by_meter[row['meter_id']].append(row)
    for meter,rows in sorted(by_meter.items()):
        labels=[bool(r['injected_event_id']) for r in rows]
        alarms=[Decimal(r['power_kw'])>=config['threshold_kw'] or (config['also_alert_zero'] and Decimal(r['power_kw'])==0) for r in rows]
        eligible=[r['source_day_quality']=='regular' for r in rows]
        for y,a,ok in zip(labels,alarms,eligible):
            if not ok: continue
            tp+=int(y and a);fp+=int(not y and a);fn+=int(y and not a)
            outside+=int(not y and a);exposure+=int(not y)
        # Noneligible points explicitly break alarm events, never bridge masked days.
        pred=intervals([a and ok for a,ok in zip(alarms,eligible)])
        truth=intervals(labels)
        candidates=[]
        for ti,(s,e) in enumerate(truth):
            first=next((i for i in range(s,e) if alarms[i]),None)
            delay.append(None if first is None else (first-s)*15)
            for pi,(a,b) in enumerate(pred):
                inter=max(0,min(e,b)-max(s,a));union=max(e,b)-min(s,a)
                iou=inter/union
                if iou>=config['event_iou_threshold']: candidates.append((-iou,ti,pi))
        used_t=set();used_p=set()
        for neg,ti,pi in sorted(candidates):
            if ti not in used_t and pi not in used_p:
                used_t.add(ti);used_p.add(pi);matches.append({'meter':meter,'iou':-neg})
        true_events.extend(truth);pred_events.extend(pred)
    def scores(t,p,n):
        return {'tp':t,'fp_under_injection_labels':p,'fn':n,'precision':t/(t+p) if t+p else None,
                'recall':t/(t+n) if t+n else None,'f1':2*t/(2*t+p+n) if 2*t+p+n else None}
    return {'points':scores(tp,fp,fn),'events':scores(len(matches),len(pred_events)-len(matches),len(true_events)-len(matches)),
            'outside_injected_alert_points':outside,'outside_region_meter_days':exposure/96,
            'outside_alert_points_per_meter_day':outside/(exposure/96) if exposure else None,
            'detected_event_delay_minutes':[d for d in delay if d is not None],
            'events_with_no_alert_point':sum(d is None for d in delay),
            'interpretation':'FP is only relative to inserted labels; outside-region UCI is not verified normal. Delays use source 15-minute intervals, not replay wall time.'}


def build():
    plan=json.loads((ROOT/'research/week04/replay_plan.json').read_text())
    cfg=json.loads((ROOT/'research/week09/CONFIG.json').read_text())
    source=ROOT/plan['source_subset'];assert digest(source)==plan['source_sha256']
    with source.open(encoding='utf-8',newline='') as f: original=list(csv.DictReader(f))
    rows=[{**r,'original_power_kw':r['power_kw'],'injected_event_id':'','anomaly_type':''} for r in original]
    train=defaultdict(list);hours=defaultdict(lambda:defaultdict(list));groups=defaultdict(list)
    for idx,r in enumerate(rows):
        groups[(r['meter_id'],r['split'])].append(idx)
        if r['split']=='train' and r['source_day_quality']=='regular':
            power=Decimal(r['power_kw']);train[r['meter_id']].append(power)
            hours[r['meter_id']][r['source_local_time'][11:13]].append(power)
    scales={m:max(Decimal(1),statistics.median(v)) for m,v in train.items()}
    low_hour={m:min(h,key=lambda k:(statistics.median(h[k]),k)) for m,h in hours.items()}
    rng=random.Random(cfg['seed']);events=[]
    for split in cfg['splits']:
        for meter in sorted(train):
            indices=groups[(meter,split)];chosen=[]
            for kind,length in cfg['types'].items():
                candidates=[]
                for pos in range(0,len(indices)-length+1):
                    batch=[rows[x] for x in indices[pos:pos+length]]
                    if any(r['source_day_quality']!='regular' for r in batch): continue
                    if any(abs(pos-old)<cfg['minimum_separation_intervals'] for old in chosen): continue
                    if kind=='contextual' and (batch[0]['source_local_time'][11:13]!=low_hour[meter] or batch[0]['source_local_time'][14:16]!='00'): continue
                    candidates.append(pos)
                if not candidates: raise ValueError(f'No feasible injection {meter}/{split}/{kind}')
                pos=rng.choice(candidates);chosen.append(pos);eid=f'{split}-{meter}-{kind}'
                for index in indices[pos:pos+length]:
                    row=rows[index];x=Decimal(row['power_kw']);scale=scales[meter]
                    y=3*x+scale if kind=='spike' else Decimal('1.8')*x+Decimal('.25')*scale if kind=='sustained' else x+2*scale
                    row.update(power_kw=str(y),injected_event_id=eid,anomaly_type=kind)
                events.append({'event_id':eid,'meter':meter,'split':split,'type':kind,'points':length,
                               'start':rows[indices[pos]]['source_local_time'],'last':rows[indices[pos+length-1]]['source_local_time']})
    assert all(a['power_kw']==b['power_kw'] for a,b in zip(original,rows) if a['split']=='train' or a['source_day_quality']!='regular')
    assert all(all(a[k]==b[k] for k in a if k!='power_kw') for a,b in zip(original,rows))
    OUT.mkdir(parents=True,exist_ok=True)
    target=OUT/'uci_labeled.csv'
    with target.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    (OUT/'events.json').write_bytes(encoded(events))
    report={'source_sha256':digest(source),'config_sha256':digest(ROOT/'research/week09/CONFIG.json'),
            'labeled_sha256':digest(target),'rows':len(rows),'injected_events':len(events),
            'injected_points':sum(bool(r['injected_event_id']) for r in rows),
            'train_unchanged':True,'dst_unchanged':True,'metadata_unchanged':True,
            'event_types':dict(Counter(e['type'] for e in events)),
            'train_scale_kw':{m:str(v) for m,v in scales.items()},'train_low_hour':low_hour,'splits':{}}
    for split in cfg['splits']:
        subset=[r for r in rows if r['split']==split]
        clean=[{**r,'power_kw':r['original_power_kw']} for r in subset]
        report['splits'][split]={'injected':evaluate(subset,cfg),'original_at_same_labels':evaluate(clean,cfg)}
    # All labeled events + local 2-step context, sorted chronologically. Sparse gaps
    # are kept as gaps; this integration sample checks value preservation, not scores.
    wanted=set()
    for indices in groups.values():
        for pos,index in enumerate(indices):
            if rows[index]['injected_event_id']:
                wanted.update(indices[max(0,pos-2):pos+3])
    sample=[normalize(rows[i],plan) for i in sorted(wanted)]
    schedule=make_schedule(sample,plan,'C0_ordered');expected=reference(schedule,plan)
    expected['counts']['accepted']=expected['accepted_unique']
    (OUT/'pipeline.schedule.jsonl').write_bytes(b''.join(encoded(x) for x in schedule))
    (OUT/'pipeline.expected.json').write_bytes(encoded(expected))
    report['pipeline_sample_points']=len(sample)
    (ROOT/'research/week09/verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('splits','train_scale_kw','train_low_hour')},indent=2))
    return report


if __name__=='__main__': build()
