"""Compare dbt's star schema with Iceberg Gold before publishing a revision."""
from datetime import datetime, timezone
import hashlib
import json
import sys

import duckdb
from .quality import OUT, ROOT, PLAN, save

LAKE=ROOT/'artifacts/lakehouse'
TARGET=OUT/'target'
MODELS={'stg_silver','dim_date','dim_time','dim_meter','fact_alert','fact_energy','monthly_usage'}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    manifest=read(TARGET/'manifest.json')
    run=read(TARGET/'run_results.json')
    gold=read(LAKE/'gold.json')
    quality=read(OUT/'quality.json')
    if (quality['sha256']!=gold['source_sha256'] or quality['sha256']!=PLAN['source_sha256']
        or quality['quarantined'] or not all(quality['checks'].values())):
        raise ValueError('Input changed or rejected')
    if run['metadata']['invocation_id']!=manifest['metadata']['invocation_id']:
        raise ValueError('dbt run/manifest mismatch')
    tests=[t for t in run['results'] if t['unique_id'].startswith('test.')]
    if len(tests)<17 or any(t['status'] not in ('success','pass') for t in run['results']):
        raise ValueError('Incomplete dbt verification')
    graph={}
    with duckdb.connect(str(OUT/'star.duckdb'),read_only=True,config={'threads':1}) as db:
        for name in sorted(MODELS):
            node=manifest['nodes']['model.energy.'+name]
            parents=[p.split('.')[-1] for p in node['depends_on']['nodes']]
            if not set(parents)<=MODELS:
                raise ValueError('Unknown dependency')
            graph[name]=dict(parents=sorted(parents),rows=db.execute(
                f'select count(*) from {name}').fetchone()[0],sql_sha256=node['checksum']['checksum'])
        results=db.execute('select * from monthly_usage order by meter_id,month_id')
        columns=[c[0] for c in results.description]
        dbt_rows=[dict(zip(columns,v)) for v in results.fetchall()]
    if (len(dbt_rows)!=120 or dbt_rows!=[{k:r[k] for k in columns} for r in gold['monthly']]
        or graph['fact_energy']['rows']!=347520 or graph['fact_alert']['rows']!=sum(r['alerts'] for r in gold['monthly'])):
        raise ValueError('dbt star schema differs from Iceberg')
    save(OUT/'lineage.json',dict(tests=len(tests),models=graph,matched=len(dbt_rows),
         source_sha256=quality['sha256'],parquet_sha256=digest(LAKE/'silver.parquet'),
         gold_sha256=digest(LAKE/'gold.json'),invocation=manifest['metadata']['invocation_id']))
    print('PASS dbt star and Iceberg Gold',len(dbt_rows),'months',len(tests),'tests')


def promote():
    from lakehouse.serving import sync
    report=read(LAKE/'gold.json')
    lineage=read(OUT/'lineage.json')
    if (lineage['gold_sha256']!=digest(LAKE/'gold.json') or
        lineage['parquet_sha256']!=digest(LAKE/'silver.parquet')):
        raise ValueError('Stale approval')
    with duckdb.connect(config={'threads':1,'memory_limit':'256MB'}) as db:
        db.read_parquet(str(LAKE/'silver.parquet')).create_view('silver')
        report['reconciliation']=sync(report['monthly'],db)
    report['lineage']=lineage
    report['quality_gate']=read(OUT/'quality.json')
    report['published_at']=datetime.now(timezone.utc).isoformat(timespec='seconds')
    save(LAKE/'published.json',report)
    print('PASS Flink, ClickHouse and Gold',report['reconciliation'])


if __name__=='__main__':
    {'check':check,'publish':promote}[sys.argv[1]]()
