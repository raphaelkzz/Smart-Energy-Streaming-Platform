"""Rebuild one month on a copy and switch only after checking the full six-month result."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import duckdb
from .quality import ROOT, OUT


def main(month):
    if month not in {f'2014-{m:02d}' for m in range(1,7)}:
        raise ValueError('Choose a 2014 H1 month')
    gold=json.loads((ROOT/'artifacts/lakehouse/published.json').read_text())
    lineage=gold['lineage']
    if hashlib.sha256((ROOT/'artifacts/lakehouse/silver.parquet').read_bytes()).hexdigest()!=lineage['parquet_sha256']:
        raise ValueError('Silver changed. Rebuild the full DAG')
    for model,meta in lineage['models'].items():
        sql=(ROOT/f'ops/dbt/models/{model}.sql').read_text(encoding='utf-8')
        # dbt hashes model text after trimming surrounding whitespace.
        if hashlib.sha256(sql.strip().encode()).hexdigest()!=meta['sql_sha256']:
            raise ValueError('Changed dbt model. Rebuild the full DAG')
    star=OUT/'star.duckdb'
    tmp=OUT/'backfill.duckdb'
    shutil.copyfile(star,tmp)
    subprocess.run(['/home/airflow/analytics/bin/dbt','run','--project-dir','ops/dbt',
                    '--profiles-dir','ops/dbt','--select','monthly_usage','--vars',json.dumps({'month':month}),
                    '--target-path',str(OUT/'backfill_target'),'--threads','1'],check=True,cwd=ROOT,
                   env={**os.environ,'DBT_LOG_PATH':str(OUT/'logs'),'ENERGY_STAR':str(tmp)})
    with duckdb.connect(str(tmp),read_only=True) as db:
        actual=db.sql('select * from monthly_usage order by meter_id,month_id').fetchall()
        if actual!=[tuple(r[k] for k in ('meter_id','month_id','kwh','peak_kw','valid_slots','alerts','peak_hour'))
                    for r in gold['monthly']]:
            raise ValueError('Backfill diverged from published Gold')
    os.replace(tmp,star)
    print('PASS dbt backfill:',month,'20 rows refreshed, 120 checked')


if __name__=='__main__':
    main(sys.argv[1])
