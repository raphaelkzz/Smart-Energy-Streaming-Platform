"""Airflow sequential execution: no permanent scheduler or Redis required for dag.test()."""
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
import json
import os
import smtplib
import subprocess
import time

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.state import DagRunState
from ops.quality import OUT, ROOT, save

BIN='/home/airflow/analytics/bin/'
JOBS={
    'quality':[BIN+'python','-m','ops.quality'],
    'iceberg':[BIN+'python','-m','lakehouse.build'],
    'dbt_star':[BIN+'dbt','build','--project-dir','ops/dbt','--profiles-dir','ops/dbt',
                '--target-path',str(OUT/'target'),'--threads','1','--no-use-colors','--full-refresh'],
    'lineage':[BIN+'python','-m','ops.release','check'],
    'publish':[BIN+'python','-m','ops.release','publish']
}
STATE=OUT/'metrics/state.json'


def notify(context):
    task=context['task_instance'].task_id
    msg=EmailMessage()
    msg['To']='operator@example.test'
    msg['From']='pipeline@example.test'
    msg['Subject']='Smart Energy - task failed: '+task
    msg.set_content('Review Airflow task logs and artifacts/ops/quality.json. Run: '+context['run_id'])
    with smtplib.SMTP('mailpit',1025,timeout=5) as mail:
        mail.send_message(msg)


def execute(name,**context):
    STATE.parent.mkdir(exist_ok=True)
    run_id=context['run_id']
    state=json.loads(STATE.read_text()) if STATE.exists() else {}
    if state.get('run_id')!=run_id:
        state=dict(run_id=run_id,started=time.time(),last_success=state.get('last_success',0),
                   tasks={n:{'status':'waiting'} for n in JOBS})
    task=state['tasks'][name]
    task.update(started=time.time(),status='running',attempt=context['ti'].try_number)
    state['status']='running'
    save(STATE,state)
    try:
        env={**os.environ,'DBT_LOG_PATH':str(OUT/'logs'),'DBT_PROFILES_DIR':str(ROOT/'ops/dbt'),
             'GX_ANALYTICS_ENABLED':'false'}
        subprocess.run(JOBS[name],cwd=ROOT,check=True,timeout=420,env=env)
        if name=='quality':
            state['quality']=json.loads((OUT/'quality.json').read_text())
        if name=='lineage':
            state['dbt']=json.loads((OUT/'lineage.json').read_text())['tests']
        if name=='publish':
            state.update(status='success',last_success=time.time())
        task['status']='success'
    except Exception:
        state['status']=task['status']='failed'
        if name=='quality' and (OUT/'quality.json').exists():
            state['quality']=json.loads((OUT/'quality.json').read_text())
        raise
    finally:
        task['seconds']=round(time.time()-task['started'],3)
        state['elapsed']=round(time.time()-state['started'],3)
        peak=Path('/sys/fs/cgroup/memory.peak')
        if peak.exists():
            state['peak_bytes']=int(peak.read_text())
        save(STATE,state)
        if state['status']=='success':
            # Package only task measurements, never the local logs or rejected source rows.
            published=ROOT/'artifacts/lakehouse/published.json'
            report=json.loads(published.read_text())
            report['operations']={k:v for k,v in state.items() if k!='quality'}
            if (OUT/'drill.json').exists():
                report['drill']=json.loads((OUT/'drill.json').read_text())
            save(published,report)


with DAG('energy_h1',start_date=datetime(2024,1,1,tzinfo=timezone.utc),schedule='0 2 * * *',
         max_active_runs=1,catchup=False,default_args={'retries':1,'retry_delay':timedelta(seconds=5),
                                                     'on_failure_callback':notify}) as dag:
    previous=None
    for job in JOBS:
        current=PythonOperator(task_id=job,python_callable=execute,op_kwargs={'name':job})
        if previous:
            previous >> current
        previous=current

if __name__=='__main__':
    if dag.test().state != DagRunState.SUCCESS:
        raise SystemExit(1)
