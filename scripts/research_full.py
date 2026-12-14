"""Bounded-memory complete UCI replay for the research Flink branch.

Stores the independent oracle in SQLite and compares one meter at a time. No
full-dataset Python object graph and no high-frequency full-table client scans.
"""
import argparse
import csv
import json
import sqlite3
import time
from collections import deque
from decimal import Decimal
from confluent_kafka import Producer
from research_runner import ROOT, OUT, Probe, digest, encoded, compare, normalize, make_schedule


def run(run_id, rate=2000, timeout=600):
    import re
    if not re.fullmatch('[A-Za-z0-9_-]+',run_id): raise ValueError('Unsafe run ID')
    plan=json.loads((ROOT/'research/week04/replay_plan.json').read_text())
    source=ROOT/plan['source_subset'];assert digest(source)==plan['source_sha256']
    OUT.mkdir(parents=True,exist_ok=True);base=OUT/run_id
    if base.with_suffix('.sqlite').exists() or base.with_suffix('.result.json').exists(): raise ValueError('Use new run ID')
    db=sqlite3.connect(base.with_suffix('.sqlite'))
    db.execute('CREATE TABLE oracle(meter TEXT,start INTEGER,end INTEGER,power TEXT,energy TEXT,PRIMARY KEY(meter,start))')
    count=0;last=deque(maxlen=20);meters=set();batch=[]
    with source.open(encoding='utf-8',newline='') as f,base.with_suffix('.schedule.jsonl').open('wb') as target:
        for r in csv.DictReader(f):
            e=normalize(r,plan);last.append(e);meters.add(e['meter_id'])
            target.write(encoded({'run_id':run_id,'delivery_seq':count,'partition':0,'event':e}))
            batch.append((e['meter_id'],e['event_time_ms'],e['interval_end_ms'],e['power_kw'],str(Decimal(e['power_kw'])/4)))
            count+=1
            if len(batch)==1000:
                db.executemany('INSERT INTO oracle VALUES(?,?,?,?,?)',batch);batch.clear()
        db.executemany('INSERT INTO oracle VALUES(?,?,?,?,?)',batch);db.commit()
        tail=make_schedule(list(last),plan,'C0_ordered')[len(last):]
        for i,m in enumerate(tail):
            m.update(run_id=run_id,delivery_seq=count+i)
            target.write(encoded(m))
    expected_wm=max(m['event']['event_time_ms'] for m in tail)-plan['watermark_lag_ms']
    messages=count+len(tail);errors=[];offsets=[]
    producer=Producer({'bootstrap.servers':'localhost:19092','enable.idempotence':True,'acks':'all','message.timeout.ms':180000})
    def delivery(error,msg):
        if error: errors.append(str(error))
        else: offsets.append(msg.offset())
    begin=time.monotonic()
    with base.with_suffix('.schedule.jsonl').open(encoding='utf-8') as f:
        for i,line in enumerate(f):
            time.sleep(max(0,begin+i/rate-time.monotonic()))
            payload=json.loads(line);payload['produced_at_ms']=int(time.time()*1000)
            while True:
                try: producer.produce('energy.research.raw',key=run_id,value=json.dumps(payload,separators=(',',':')),partition=0,on_delivery=delivery);break
                except BufferError: producer.poll(.1)
            producer.poll(0)
            if i and i%50000==0: print(f'Sent {i}/{messages}',flush=True)
    remaining=producer.flush(180);sent_elapsed=time.monotonic()-begin
    if remaining: errors.append(f'{remaining} unconfirmed')
    probe=Probe('flink');polls=[];deadline=time.monotonic()+timeout;stable=0
    while time.monotonic()<deadline:
        try:
            audit=probe.audit(run_id);wm=probe.watermark(run_id)
            polls.append({'at':time.monotonic(),'audit':audit,'watermark':wm})
            if audit=={'accepted':count,'tail':len(tail)} and wm==expected_wm: stable+=1
            else: stable=0
            if stable>=2: break
        except Exception as ex: polls.append({'at':time.monotonic(),'error':str(ex)})
        time.sleep(2)
    parts=[]
    for meter in sorted(meters):
        expected={'windows':[{'meter_id':m,'window_start_ms':s,'window_end_ms':e,'avg_kw':p,'energy_kwh':k,'reading_count':1}
                             for m,s,e,p,k in db.execute('SELECT * FROM oracle WHERE meter=? ORDER BY start',(meter,))]}
        rows=probe.query(f"SELECT meter_id,window_start_ms,window_end_ms,power_kw,energy_kwh,reading_count FROM smart_energy.research_records FINAL WHERE kind='window' AND run_id='{run_id}' AND meter_id='{meter}'")
        parts.append({'meter':meter,**compare(rows,expected)})
    # Check total as well so an unexpected extra meter cannot escape per-meter checks.
    total=int(probe.query(f"SELECT count(*) FROM smart_energy.research_records FINAL WHERE kind='window' AND run_id='{run_id}'")[0][0])
    audit=probe.audit(run_id)
    result={'run_id':run_id,'engine':'flink','scenario':'C0_ordered_full','source_sha256':digest(source),
            'schedule_sha256':digest(base.with_suffix('.schedule.jsonl')),'expected_windows':count,'observed_windows':total,
            'actual_counts':audit,'expected_counts':{'accepted':count,'tail':len(tail)},'broker_confirmed':len(offsets),
            'offsets':[min(offsets),max(offsets)] if offsets else [],'producer_errors':errors,'stability_verified':stable>=2,
            'sender':{'messages':messages,'elapsed_seconds':sent_elapsed,'actual_messages_per_second':messages/sent_elapsed},
            'missing':sum(p['missing'] for p in parts),'extra':sum(p['extra'] for p in parts),
            'mismatches':[x for p in parts for x in p['mismatches']],
            'max_absolute_error':str(max(Decimal(p['max_absolute_error']) for p in parts)),'meters':parts,
            'scope':'Full-data correctness; client latency/resource benchmark uses separate pilot runs.'}
    result['pass']=stable>=2 and not errors and len(offsets)==messages and total==count and all(p['pass'] for p in parts)
    base.with_suffix('.result.json').write_bytes(encoded(result));base.with_suffix('.polls.json').write_bytes(encoded(polls))
    db.close();print(json.dumps({k:v for k,v in result.items() if k!='meters'},indent=2),flush=True)
    if not result['pass']: raise AssertionError('Full-data verification failed')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-id',required=True)
    p.add_argument('--rate',type=float,default=2000);p.add_argument('--timeout',type=int,default=600)
    a=p.parse_args();run(a.run_id,a.rate,a.timeout)
