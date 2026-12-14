"""Independent invariants and deterministic regeneration for the labeled copy."""
import csv
import json
from collections import Counter
from decimal import Decimal
from anomalies_week09 import build, OUT
from plan_replay_week04 import ROOT, digest


def verify():
    first=build();second=build()
    assert first==second
    plan=json.loads((ROOT/'research/week04/replay_plan.json').read_text())
    source=ROOT/plan['source_subset']
    with source.open(newline='',encoding='utf-8') as a,(OUT/'uci_labeled.csv').open(newline='',encoding='utf-8') as b:
        old=list(csv.DictReader(a));new=list(csv.DictReader(b))
    assert len(old)==len(new)==347520
    labels=Counter();changed=0;train=0;dst=0
    for a,b in zip(old,new):
        assert all(a[k]==b[k] for k in a if k!='power_kw')
        assert a['power_kw']==b['original_power_kw']
        if b['injected_event_id']:
            assert b['split'] in ('validation','test') and b['source_day_quality']=='regular'
            assert Decimal(b['power_kw'])>Decimal(a['power_kw'])
            labels[(b['split'],b['anomaly_type'])]+=1;changed+=1
        else: assert a['power_kw']==b['power_kw']
        train+=a['split']=='train';dst+=a['source_day_quality']=='dst_transition_day'
    assert changed==520 and train==208500 and dst==1920
    assert all(labels[(s,t)]==20*n for s in ('validation','test') for t,n in [('spike',1),('sustained',8),('contextual',4)])
    # Recount fixed-threshold point confusion independently of evaluate().
    for split in ('validation','test'):
        eligible=[r for r in new if r['split']==split and r['source_day_quality']=='regular']
        alarms=[r for r in eligible if Decimal(r['power_kw'])>=50 or Decimal(r['power_kw'])==0]
        tp=sum(bool(r['injected_event_id']) for r in alarms)
        fp=len(alarms)-tp;fn=sum(bool(r['injected_event_id']) for r in eligible)-tp
        scores=second['splits'][split]['injected']['points']
        assert (tp,fp,fn)==(scores['tp'],scores['fp_under_injection_labels'],scores['fn'])
    result={'pass':True,'rebuilds':2,'first_sha256':first['labeled_sha256'],'second_sha256':second['labeled_sha256'],
            'source_unchanged':digest(source)==plan['source_sha256'],'rows':len(new),'changed_points':changed,
            'train_unchanged_rows':train,'dst_unchanged_rows':dst,'independent_point_metrics_match':True,
            'generator_sha256':digest(ROOT/'scripts/anomalies_week09.py')}
    (ROOT/'research/week09/reproducibility.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    return result


if __name__=='__main__': verify()
