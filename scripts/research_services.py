"""Start only one research branch; preserve all existing volumes and evidence."""
import argparse
import json
import time
from research_runner import ROOT, DATABASE, compose, Probe, http_json


def start(engine):
    compose('up','-d','--wait','redpanda')
    compose('exec','-T','redpanda','rpk','-X','brokers=redpanda:9092','topic','create',
            'energy.research.raw','energy.research.flink','--if-not-exists','--partitions','1','--replicas','1')
    if engine=='risingwave':
        compose('stop','jobmanager','taskmanager','clickhouse')
        compose('up','-d','redpanda','risingwave')
        import psycopg
        deadline=time.monotonic()+90
        while True:
            try:
                with psycopg.connect(host='localhost',port=4566,user='root',dbname='dev',autocommit=True,connect_timeout=3) as c:
                    names=[x[0] for x in c.execute('SELECT name FROM rw_catalog.rw_databases').fetchall()]
                    if DATABASE not in names: c.execute('CREATE DATABASE '+DATABASE)
                with psycopg.connect(host='localhost',port=4566,user='root',dbname=DATABASE,autocommit=True,connect_timeout=3) as c:
                    names=[x[0].split('.')[-1] for x in c.execute('SHOW MATERIALIZED VIEWS').fetchall()]
                    if 'research_windows' not in names: c.execute((ROOT/'risingwave/sql/research.sql').read_text())
                break
            except psycopg.OperationalError:
                if time.monotonic()>deadline: raise
                time.sleep(1)
    else:
        compose('stop','risingwave')
        compose('up','-d','redpanda','jobmanager','taskmanager','clickhouse')
        p=Probe('flink');deadline=time.monotonic()+90
        while True:
            try: p.query('SELECT 1');http_json('/overview');break
            except Exception:
                if time.monotonic()>deadline: raise
                time.sleep(1)
        if not any(j['state']=='RUNNING' for j in http_json('/jobs/overview')['jobs']):
            compose('run','--rm','--no-deps','research-job')
        while not any(j['state']=='RUNNING' for j in http_json('/jobs/overview')['jobs']):
            if time.monotonic()>deadline: raise TimeoutError('Flink job did not reach RUNNING')
            time.sleep(1)
    print(engine+' ready',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine',choices=['flink','risingwave'])
    start(parser.parse_args().engine)
