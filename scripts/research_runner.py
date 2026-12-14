"""Real Kafka integration runs with independent week-4 oracle and client visibility probes.

Install scripts/research_requirements.txt in a venv. Use the isolated Compose project
smart-energy-research; this script never deletes topics, volumes, or prior run files.
"""
import argparse
import base64
import csv
import json
import math
import re
import subprocess
import threading
import time
import urllib.request
from collections import Counter
from decimal import Decimal
from pathlib import Path

from plan_replay_week04 import ROOT, digest, encoded, make_schedule, normalize, reference
from measure_week06 import memory_bytes

COMPOSE = ['docker','compose','-p','smart-energy-research','-f','compose.yaml','-f','compose.research.yaml','--profile','research','--profile','week07']
OUT = ROOT / 'artifacts/research'
DATABASE = 'research_20261106'


def command(*args, timeout=240):
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=timeout)
    if r.returncode:
        raise RuntimeError(f'Command failed ({args[:4]}): {r.stderr[-3000:]} {r.stdout[-3000:]}')
    return r.stdout


def compose(*args, **kw):
    return command(*COMPOSE, *args, **kw)


def http_json(path):
    with urllib.request.urlopen('http://localhost:8081'+path,timeout=10) as r:
        return json.load(r)


class Probe:
    def __init__(self, engine):
        self.engine, self.conn = engine, None
        config = json.loads(compose('config','--format','json'))
        env = config['services']['clickhouse']['environment']
        self.auth = base64.b64encode(f"{env['CLICKHOUSE_USER']}:{env['CLICKHOUSE_PASSWORD']}".encode()).decode()

    def query(self, sql):
        if self.engine == 'risingwave':
            import psycopg
            if self.conn is None or self.conn.closed:
                self.conn=psycopg.connect(host='127.0.0.1',port=4566,user='root',dbname=DATABASE,autocommit=True,connect_timeout=5)
            try:
                return self.conn.execute(sql).fetchall()
            except Exception:
                self.conn.close(); self.conn=None
                raise
        request=urllib.request.Request('http://127.0.0.1:8123/',data=(sql+' FORMAT JSONCompact').encode(),headers={'Authorization':'Basic '+self.auth})
        with urllib.request.urlopen(request,timeout=5) as response:
            return json.load(response)['data']

    def windows(self,run):
        if self.engine=='risingwave':
            return self.query(f"SELECT meter_id,window_start_ms,window_end_ms,power_kw,energy_kwh,reading_count FROM research_windows WHERE run_id='{run}'")
        return self.query(f"SELECT meter_id,window_start_ms,window_end_ms,power_kw,energy_kwh,reading_count FROM smart_energy.research_records FINAL WHERE kind='window' AND run_id='{run}'")

    def audit(self,run):
        table='research_audit' if self.engine=='risingwave' else 'smart_energy.research_records FINAL'
        filt='' if self.engine=='risingwave' else " AND kind='audit'"
        return {r[0]:int(r[1]) for r in self.query(f"SELECT reason,count(*) FROM {table} WHERE run_id='{run}'{filt} GROUP BY reason")}

    def watermark(self,run):
        if self.engine=='risingwave':
            rows=self.query(f"SELECT watermark_ms FROM research_frontier WHERE run_id='{run}'")
        else:
            rows=self.query(f"SELECT max(watermark_ms) FROM smart_energy.research_records FINAL WHERE kind='audit' AND run_id='{run}'")
        return int(rows[0][0]) if rows else -1


def fixture(intervals,scenario,run):
    plan=json.loads((ROOT/'research/week04/replay_plan.json').read_text(encoding='utf-8'))
    source=ROOT/plan['source_subset']
    if digest(source)!=plan['source_sha256']:
        raise ValueError('UCI checksum changed')
    if scenario=='A_labeled':
        schedule=[json.loads(x) for x in (ROOT/'artifacts/week09/pipeline.schedule.jsonl').read_text().splitlines()]
        expected=json.loads((ROOT/'artifacts/week09/pipeline.expected.json').read_text())
        for i,item in enumerate(schedule): item.update(run_id=run,delivery_seq=i,partition=0)
        return schedule,expected,plan
    events=[]
    with source.open(encoding='utf-8',newline='') as f:
        for row in csv.DictReader(f):
            if scenario=='W13_demo':
                day=row['source_local_time'][:10]
                if day>'2014-06-01': break
                if day!='2014-06-01' or row['meter_id'] not in ('MT_002','MT_003'): continue
            elif len(events)>=intervals*20: break
            events.append(normalize(row,plan))
    if scenario=='W13_demo' and len(events)!=192: raise ValueError('Incomplete June 1 replay')
    scenario_name='C0_ordered' if scenario in ('C4_json','W13_demo') else scenario
    schedule=make_schedule(events,plan,scenario_name)
    expected=reference(schedule,plan)
    expected['counts']['accepted']=expected['accepted_unique']
    if scenario=='C4_json':
        schedule.insert(0,{'raw_payload':'{broken JSON'})
        expected['counts']['parse_error']=1
    for i,item in enumerate(schedule):
        item.update(run_id=run,delivery_seq=i,partition=0)
    return schedule,expected,plan


def compare(rows,expected):
    observed={}
    for meter,start,end,power,energy,count in rows:
        key=(meter,int(start))
        if key in observed: raise AssertionError(f'Duplicate output key {key}')
        observed[key]=(int(end),Decimal(str(power)),Decimal(str(energy)),int(count))
    oracle={(r['meter_id'],r['window_start_ms']):r for r in expected['windows']}
    missing=set(oracle)-set(observed);extra=set(observed)-set(oracle)
    mismatches=[];largest=Decimal(0)
    for key in oracle.keys()&observed.keys():
        e=oracle[key];a=observed[key]
        if (a[0],a[3])!=(e['window_end_ms'],e['reading_count']): mismatches.append(str(key)+':bounds/count')
        for actual,field in ((a[1],'avg_kw'),(a[2],'energy_kwh')):
            reference_value=Decimal(e[field]);difference=abs(actual-reference_value);largest=max(largest,difference)
            if difference>max(Decimal('0.000001'),abs(reference_value)*Decimal('0.000000001')):
                mismatches.append(str(key)+':'+field)
    return {'expected_windows':len(oracle),'observed_windows':len(observed),'missing':len(missing),'extra':len(extra),'mismatches':mismatches[:10],'max_absolute_error':str(largest),'pass':not(missing or extra or mismatches)}


def percentile(values,p):
    return sorted(values)[max(0,math.ceil(len(values)*p)-1)] if values else None


def run_case(engine,scenario,intervals,rate,run_id,fault=None,timeout=240,trace=False):
    from confluent_kafka import Producer
    if scenario=='W13_demo':
        intervals=96  # One full day per meter in this fixed two-meter fixture.
    if not re.fullmatch('[A-Za-z0-9_-]+',run_id): raise ValueError('Unsafe run ID')
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/run_id
    if path.with_suffix('.result.json').exists(): raise ValueError('Use a new run ID; existing evidence is preserved')
    schedule,expected,plan=fixture(intervals,scenario,run_id)
    path.with_suffix('.schedule.jsonl').write_bytes(b''.join(encoded(x) for x in schedule))
    path.with_suffix('.expected.json').write_bytes(encoded(expected))
    probe=Probe(engine)
    producer=Producer({'bootstrap.servers':'localhost:19092','enable.idempotence':True,'acks':'all','message.timeout.ms':180000})
    done=threading.Event();stop=threading.Event();failures=[];resources=[];sent_at={};confirm=[];fault_record={};sender_stats={}
    services=['redpanda','risingwave'] if engine=='risingwave' else ['redpanda','jobmanager','taskmanager','clickhouse']
    ids=compose('ps','-q',*services).splitlines()
    if len(ids)!=len(services): raise RuntimeError('Required services are not running')

    def sample():
        while not stop.is_set():
            try:
                items=[json.loads(x) for x in command('docker','stats','--no-stream','--format','{{json .}}',*ids,timeout=15).splitlines()]
                resources.append({'at_monotonic':time.monotonic(),'containers':[{'name':x['Name'],'cpu_percent':float(x['CPUPerc'].strip('%')),'memory_bytes':memory_bytes(x['MemUsage'])} for x in items]})
            except Exception as e: resources.append({'error':str(e)})
            stop.wait(1)

    def delivery(err,msg):
        if err: failures.append(str(err))
        else: confirm.append(msg.offset())

    def send():
        begin=time.monotonic()
        try:
            for i,item in enumerate(schedule):
                target=begin+i/rate if rate else begin
                time.sleep(max(0,target-time.monotonic()))
                now=time.monotonic()
                if 'event' in item and item['event'].get('record_kind')=='measurement':
                    e=item['event'];sent_at.setdefault((e.get('meter_id'),e.get('event_time_ms')),now)
                payload=item.get('raw_payload')
                if payload is None: payload=json.dumps({**item,'produced_at_ms':int(time.time()*1000)},separators=(',',':'))
                while True:
                    try: producer.produce('energy.research.raw',key=run_id,value=payload,partition=0,on_delivery=delivery);break
                    except BufferError: producer.poll(.1)
                producer.poll(0)
            remaining=producer.flush(180)
            if remaining: failures.append(f'{remaining} unconfirmed')
            sender_stats.update(elapsed_seconds=time.monotonic()-begin,messages=len(schedule),actual_messages_per_second=len(schedule)/(time.monotonic()-begin))
        except Exception as e: failures.append(str(e))
        finally: done.set()

    def interrupt():
        # Rate/duration chosen by CLI: inject after first checkpoint has had time to complete.
        if stop.wait(10): return
        try:
            if engine=='flink':
                jobs=http_json('/jobs/overview')['jobs'];jid=next(j['jid'] for j in jobs if j['state']=='RUNNING')
                fault_record['checkpoints_before']=http_json('/jobs/'+jid+'/checkpoints')
            fault_record.update(service=fault,started_monotonic=time.monotonic())
            compose('restart',fault,timeout=120)
            fault_record['command_finished_monotonic']=time.monotonic()
        except Exception as e: fault_record['error']=str(e)

    threads=[threading.Thread(target=sample,daemon=True),threading.Thread(target=send,daemon=True)]
    if fault: threads.append(threading.Thread(target=interrupt,daemon=True))
    for thread in threads: thread.start()
    visible={};polls=[];rows=[];audit={};stable_since=None;last_signature=None;stability_verified=False
    began=time.monotonic();deadline=began+timeout
    try:
        while time.monotonic()<deadline:
            started=time.monotonic()
            try:
                rows=probe.windows(run_id)
                windows_finished=time.monotonic()
                audit=probe.audit(run_id);wm=probe.watermark(run_id)
                observed=time.monotonic()
                for row in rows: visible.setdefault((row[0],int(row[1])),windows_finished if trace else observed)
                polls.append({'started':started,'finished':observed,'windows':len(rows),'audits':sum(audit.values()),'watermark_ms':wm})
                if trace: polls[-1]['windows_finished']=windows_finished
                if fault_record.get('started_monotonic') and observed>fault_record.get('command_finished_monotonic',float('inf')):
                    fault_record.setdefault('first_successful_query_monotonic',observed)
                signature=(len(rows),tuple(sorted(audit.items())),wm)
                complete=done.is_set() and sum(audit.values())==len(schedule) and wm==expected['final_watermark_ms']
                if complete and signature==last_signature:
                    stable_since=stable_since or observed
                    if observed-stable_since>=2:
                        stability_verified=True
                        break
                else: stable_since=None
                last_signature=signature
            except Exception as e:
                polls.append({'started':started,'error':str(e)[:300]})
            time.sleep(.25)
    finally:
        stop.set()
        for thread in threads: thread.join(timeout=20)
    result=compare(rows,expected)
    expected_counts={k:v for k,v in expected['counts'].items() if v}
    result.update(run_id=run_id,engine=engine,scenario=scenario,intervals=intervals,rate=rate,
                  source_sha256=plan['source_sha256'],schedule_sha256=digest(path.with_suffix('.schedule.jsonl')),
                  expected_counts=expected_counts,actual_counts=audit,broker_confirmed=len(confirm),
                  offsets=[min(confirm),max(confirm)] if confirm else [],sender=sender_stats,producer_errors=failures,
                  stability_verified=stability_verified)
    result['pass']=result['pass'] and audit==expected_counts and len(confirm)==len(schedule) and not failures and result['stability_verified']
    delays=[(stamp-sent_at[key])*1000 for key,stamp in visible.items() if key in sent_at]
    if trace:
        with path.with_suffix('.visibility.csv').open('x',encoding='utf-8',newline='') as handle:
            writer=csv.writer(handle)
            writer.writerow(['meter_id','window_start_ms','send_monotonic_s','visible_monotonic_s'])
            for key,stamp in sorted(visible.items()):
                writer.writerow([*key,sent_at[key],stamp])
    result['client_latency_ms']={f'p{p}':percentile(delays,p/100) for p in (50,95,99)}
    result['latency_samples']=len(delays)
    good=[r for r in resources if 'containers' in r]
    result['resources']={'samples':len(good),'memory_peak_mib':max((sum(c['memory_bytes'] for c in r['containers'])/1024**2 for r in good),default=None),
                         'cpu_peak_sum':max((sum(c['cpu_percent'] for c in r['containers']) for r in good),default=None),
                         'scope':services}
    if fault:
        fault_record['caught_up_monotonic']=time.monotonic() if result['pass'] else None
        if engine=='flink':
            try:
                jid=next(j['jid'] for j in http_json('/jobs/overview')['jobs'] if j['state']=='RUNNING')
                fault_record['checkpoints_after']=http_json('/jobs/'+jid+'/checkpoints')
            except Exception as e: fault_record['checkpoint_read_error']=str(e)
        result['fault']=fault_record
        if fault_record.get('error') or 'command_finished_monotonic' not in fault_record: result['pass']=False
        if fault=='taskmanager':
            before=fault_record.get('checkpoints_before',{}).get('counts',{}).get('restored',0)
            after=fault_record.get('checkpoints_after',{}).get('counts',{}).get('restored',0)
            fault_record['checkpoint_restore_verified']=after>before
            result['pass']=result['pass'] and after>before
    path.with_suffix('.polls.json').write_bytes(encoded(polls))
    path.with_suffix('.resources.json').write_bytes(encoded(resources))
    path.with_suffix('.result.json').write_bytes(encoded(result))
    print(json.dumps(result,indent=2),flush=True)
    if not result['pass']: raise AssertionError('Integration verification failed; see saved evidence')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine',choices=['flink','risingwave'],required=True)
    parser.add_argument('--scenario',default='C0_ordered')
    parser.add_argument('--intervals',type=int,default=8)
    parser.add_argument('--rate',type=float,default=100)
    parser.add_argument('--run-id',required=True)
    parser.add_argument('--fault',choices=['clickhouse','taskmanager','redpanda','risingwave'])
    parser.add_argument('--timeout',type=int,default=240)
    args=parser.parse_args()
    run_case(args.engine,args.scenario,args.intervals,args.rate,args.run_id,args.fault,args.timeout)
