"""Local orchestrator launcher. Does not load the analytical stack into the host process."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'artifacts/ops'
RESEARCH=['-p','smart-energy-research','-f','compose.yaml','-f','compose.research.yaml']
MINIO=['-p','smart-energy-lake','--env-file','artifacts/api/lake.env','-f','compose.lake.yaml']
BATCH=['-p','energy-ops','--env-file','.env','--env-file','artifacts/api/lake.env','-f','compose.ops.yaml']
MONITOR=['-p','energy-monitor','-f','compose.monitor.yaml']


def compose(group,*args,capture=False):
    result=subprocess.run(['docker','compose',*group,*args],cwd=ROOT,check=True,text=True,
                          stdout=subprocess.PIPE if capture else None)
    return result.stdout


def launch(export,drill):
    WORK.mkdir(parents=True,exist_ok=True)
    for p in ['.env','artifacts/api/settings.json','artifacts/api/lake.env']:
        if not (ROOT/p).is_file():
            raise SystemExit('Complete the initial setup in README first. Missing '+p)
    compose(RESEARCH,'up','-d','--wait','--no-deps','--no-recreate','clickhouse','mailpit')
    compose(BATCH,'build','airflow')
    if drill:
        compose(BATCH,'run','--rm','-T','--entrypoint','/home/airflow/analytics/bin/python',
                'airflow','-m','ops.drill')
    running=compose(MINIO,'ps','--status','running','--services',capture=True).splitlines()
    try:
        compose(MINIO,'up','-d','--wait')
        compose(BATCH,'run','--rm','--name','smart-energy-airflow-run','-T','airflow')
        result=ROOT/'artifacts/lakehouse/published.json'
        report=json.loads(result.read_text(encoding='utf8'))
        state=json.loads((WORK/'metrics/state.json').read_text(encoding='utf8'))
        summary=report['operations']
        if (summary['status']!='success' or summary['run_id']!=state['run_id'] or
                report['reconciliation']['differences'] or report['lineage']['matched']!=120):
            raise RuntimeError('Cannot export an incomplete run')
        if export:
            dest=ROOT/'research/lakehouse/gold.json'
            temp=dest.with_suffix('.tmp')
            temp.write_bytes(result.read_bytes())
            os.replace(temp,dest)
        print('Verified DAG',summary['run_id'],summary['elapsed'],'s',summary.get('peak_bytes'),'bytes peak')
    finally:
        if 'lake-minio' not in running:
            compose(MINIO,'stop','lake-minio')


def backfill(month):
    if not (WORK/'star.duckdb').exists():
        raise SystemExit('Build the star with python -m ops.run batch first')
    compose(BATCH,'run','--rm','--name','smart-energy-airflow-run','-T',
            '--entrypoint','/home/airflow/analytics/bin/python','airflow','-m','ops.backfill',month)


def monitor():
    if not (WORK/'metrics/state.json').exists():
        raise SystemExit('Run python -m ops.run batch first')
    compose(MONITOR,'up','-d')
    url='http://127.0.0.1:13000'
    for _ in range(36):
        try:
            with urllib.request.urlopen(url+'/api/dashboards/uid/smart-batch',timeout=3) as r:
                dashboard=json.load(r)['dashboard']
            with urllib.request.urlopen(url+'/api/datasources/proxy/uid/energy-prom/api/v1/query?query=energy_task_success',timeout=3) as r:
                result=json.load(r)['data']['result']
            if len(result)==5 and len(dashboard['panels'])==10:
                print(url+'/d/smart-batch/energy')
                return
        except (OSError,KeyError,ValueError):
            pass
        time.sleep(2)
    raise RuntimeError('Check Prometheus and Grafana logs')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('command',choices=['batch','monitor','stop','backfill'])
    cli.add_argument('--month',choices=[f'2014-{n:02d}' for n in range(1,7)])
    cli.add_argument('--export',action='store_true')
    cli.add_argument('--drill',action='store_true')
    args=cli.parse_args()
    if args.command=='batch':
        launch(args.export,args.drill)
    elif args.command=='monitor':
        monitor()
    elif args.command=='backfill':
        if not args.month:
            cli.error('backfill requires --month')
        backfill(args.month)
    else:
        compose(MONITOR,'stop')
