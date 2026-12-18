"""Keep the licensed source immutable. Reject a bad batch before any table is changed."""
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import csv
import json
import hashlib
import os

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'artifacts/ops'
PLAN = json.loads((ROOT/'research/week04/replay_plan.json').read_text())
FIELDS = ['meter_id','source_local_time','power_kw','split','source_day_quality']
METERS = {f'MT_{i:03}' for i in range(2,22)}


def save(path, value):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    os.replace(tmp,path)


def classify(row,seen):
    if len(row)!=5:
        return 'schema'
    meter,label,power,split,quality=row
    if meter not in METERS:
        return 'unknown_meter'
    try:
        t=datetime.fromisoformat(label)
        if (t.isoformat(sep=' ')!=label or t.tzinfo or t.minute%15 or t.second or t.microsecond or
                not datetime(2014,1,1)<=t<datetime(2014,7,1)):
            return 'timestamp'
    except ValueError:
        return 'timestamp'
    try:
        kw=Decimal(power)
        if not kw.is_finite() or kw<0 or kw>=100000 or kw.as_tuple().exponent < -15:
            return 'power'
    except InvalidOperation:
        return 'power'
    if split not in ('train','validation','test') or quality!=(
            'dst_transition_day' if label.startswith('2014-03-30') else 'regular'):
        return 'metadata'
    key=(meter,label)
    if key in seen:
        return 'duplicate' if seen[key]==kw else 'conflict'
    seen[key]=kw
    return None


def inspect(source,quarantine):
    seen,counts,days={},Counter(),Counter()
    total=0
    with source.open(encoding='utf-8-sig',newline='') as handle,quarantine.open('w',encoding='utf8') as reject:
        reader=csv.reader(handle)
        header=next(reader,None)
        if header!=FIELDS:
            reject.write(json.dumps(dict(line=1,reason='schema',fields=header))+'\n')
            raise ValueError('Invalid CSV header')
        for total,row in enumerate(reader,1):
            problem=classify(row,seen)
            if problem:
                counts[problem]+=1
                reject.write(json.dumps(dict(line=reader.line_num,reason=problem,fields=row))+'\n')
            else:
                days[(row[0],row[1][:10])]+=1
    return dict(rows=total,accepted=len(seen),quarantined=sum(counts.values()),
                reasons=dict(counts),days=len(days),complete_days=sum(n==96 for n in days.values()))


def gx_checks(stats):
    import great_expectations as gx
    import pandas as pd
    context=gx.get_context(mode='ephemeral')
    asset=context.data_sources.add_pandas(name='audits').add_dataframe_asset(name='daily')
    batch=asset.add_batch_definition_whole_dataframe('counts').get_batch(
        batch_parameters={'dataframe':pd.DataFrame([{k:v for k,v in stats.items() if isinstance(v,int)}])})
    expected={'rows':347520,'accepted':347520,'quarantined':0,'days':3620,'complete_days':3620}
    return {k:bool(batch.validate(gx.expectations.ExpectColumnValuesToBeBetween(
        column=k,min_value=v,max_value=v)).success) for k,v in expected.items()}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=ROOT/PLAN['source_subset']
    stats=inspect(source,OUT/'quarantine.jsonl')
    save(OUT/'quality.json',stats)
    stats['checks']=gx_checks(stats)
    stats['sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
    save(OUT/'quality.json',stats)
    if stats['sha256']!=PLAN['source_sha256'] or not all(stats['checks'].values()):
        raise ValueError('Source rejected. Review local quarantine and quality report.')
    print('PASS Great Expectations',stats)


if __name__=='__main__':
    main()
