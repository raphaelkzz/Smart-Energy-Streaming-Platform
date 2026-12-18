"""Reconcile the immutable Flink replay before swapping the small Gold serving table."""
import base64
import json
import os
import shutil
import subprocess
import urllib.request

from api.data import ROOT, CONFIG, ANCHOR_MS, SOURCE_START, ClickHouse
from api.manage import COMPOSE
from .store import WORK, IN_BATCH


def sync(rows,db):
    config=json.loads(CONFIG.read_text(encoding='utf-8'))
    if config['url']!='http://127.0.0.1:8123' or config['user']!='api_week11_reader':
        raise ValueError('Expected local read-only ClickHouse config')
    if IN_BATCH:
        config['url']='http://clickhouse:8123'
        env=os.environ
    else:
        compose=json.loads(subprocess.check_output(COMPOSE+['config','--format','json'],cwd=ROOT))
        env=compose['services']['clickhouse']['environment']
    auth=base64.b64encode(f"{env['CLICKHOUSE_USER']}:{env['CLICKHOUSE_PASSWORD']}".encode()).decode()

    def execute(sql, out=None):
        request=urllib.request.Request(config['url']+'/',data=sql.encode(),
                    headers={'Authorization':'Basic '+auth})
        with urllib.request.urlopen(request,timeout=60) as response:
            if out is None:
                return response.read().decode().strip()
            with out.open('wb') as dest:
                shutil.copyfileobj(response,dest)

    path=WORK/'flink.csv'
    execute("""SELECT meter_id, window_start_ms, power_kw, energy_kwh, reading_count
          FROM smart_energy.api_week11_windows FORMAT CSVWithNames""",path)
    db.read_csv(str(path),header=True,all_varchar=True).create_view('flink')
    # Multiset comparison catches missing, duplicate, unexpected and changed readings.
    result=db.execute("""
        WITH a AS (SELECT meter_id, epoch_ms(ts)-epoch_ms(?::timestamp)+? AS stamp,
                    power_kw,energy_kwh,1 AS n FROM silver),
             b AS (SELECT meter_id,window_start_ms::bigint,power_kw::decimal(28,20),
                   energy_kwh::decimal(28,20),reading_count::int FROM flink),
             diff AS ((SELECT * FROM a EXCEPT ALL SELECT * FROM b)
                 UNION ALL (SELECT * FROM b EXCEPT ALL SELECT * FROM a))
        SELECT (SELECT count(*) FROM b), count(*) FROM diff""",[SOURCE_START,ANCHOR_MS]).fetchone()
    if result!=(347520,0):
        raise ValueError(f'Flink rows, mismatches: {result}. Gold has not been promoted.')
    target='smart_energy.lake_monthly'
    stage=target+'_staging'
    execute(f"""CREATE TABLE IF NOT EXISTS {target} (
        meter_id String, month_id String, kwh Float64, peak_kw Float64,
        valid_slots UInt32, alerts UInt32, zeros UInt32, peak_hour UInt8)
        ENGINE=MergeTree ORDER BY (meter_id,month_id)""")
    execute(f'CREATE OR REPLACE TABLE {stage} AS {target}')
    execute(f'INSERT INTO {stage} FORMAT JSONEachRow\n'+'\n'.join(json.dumps(x) for x in rows))
    select='SELECT * FROM {} ORDER BY meter_id,month_id'
    actual=json.loads(execute(select.format(stage)+' FORMAT JSON'))['data']
    if actual!=rows:
        raise ValueError('ClickHouse staging read-back mismatch')
    execute(f'GRANT SELECT ON {target} TO api_week11_reader')
    execute(f'EXCHANGE TABLES {stage} AND {target}')
    try:
        if ClickHouse(config).query(select.format(target),{})!=rows:
            raise ValueError('API read-back mismatch')
    except Exception:
        execute(f'EXCHANGE TABLES {stage} AND {target}')
        raise
    return dict(flink_rows=result[0],differences=result[1],monthly=len(actual))
