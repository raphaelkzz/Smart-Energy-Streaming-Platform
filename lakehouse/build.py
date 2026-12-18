"""Build immutable input, partitioned readings and usage reports for UCI 2014 H1."""
import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import psutil
import pyarrow as pa
from pyiceberg.expressions import EqualTo
from pyiceberg.transforms import IdentityTransform

from api import alerts
from api.data import ROOT, PLAN
from api.auth import METERS
from .store import storage, WORK, BUCKET

SOURCE = ROOT / PLAN['source_subset']
SHA = PLAN['source_sha256']
N = 347520
MONTHS = [f'2014-{i:02}' for i in range(1, 7)]
EXPORT = ROOT / 'research/lakehouse/gold.json'


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def thresholds():
    model, protocol, k, _ = alerts.frozen()
    for meter in METERS:
        for hour in range(24):
            row = dict(meter_id=meter, source_local_time=f'2014-01-01 {hour:02}:00:00',
                       source_day_quality='regular', power_kw='1')
            _, threshold, _ = alerts.scorer.predict(model, protocol, k, row)
            ensure(threshold is not None, 'Missing threshold')
            yield dict(meter_id=meter, hr=hour, threshold=threshold)


def validate(db):
    stats = db.sql("""
        SELECT count(*),count(distinct (meter_id,ts)),min(ts),max(ts),
        count(*) filter(where not eligible),count(*) filter(where power_kw=0),
        count(*) filter(where power_kw is null or power_kw<0 or ts is null or
            epoch(ts)%900<>0 or ts<'2014-01-01' or ts>='2014-07-01' or
            eligible is distinct from (cast(ts as date)<>date '2014-03-30') or
            energy_kwh is distinct from power_kw*0.25)
        FROM silver""").fetchone()
    ensure(stats[:2] == (N,N) and stats[4:] == (1920,350,0), f'Invalid grid or quality {stats}')
    ensure([m[0] for m in db.sql('select distinct meter_id from silver order by 1').fetchall()]
           == list(METERS), 'Unexpected meter scope')
    return dict(rows=stats[0], unique_keys=stats[1], start=str(stats[2]), end=str(stats[3]),
                dst=stats[4], zeros=stats[5], invalid=stats[6], meters=len(METERS),
                eligible=N-stats[4])


def publish(catalog, name, arrow, db, partition=False):
    identifier = 'energy.'+name
    table = catalog.create_table_if_not_exists(identifier, schema=arrow.schema)
    if partition and table.spec().is_unpartitioned():
        with table.update_spec() as update:
            update.add_field('month_id', IdentityTransform(), 'month_partition')
    # Repeated imports of the same release do not append duplicates or create snapshots.
    db.register('candidate',arrow)
    def same():
        db.register('persisted',table.scan().to_arrow())
        try:
            return db.sql("""SELECT NOT EXISTS (
                (SELECT * FROM candidate EXCEPT ALL SELECT * FROM persisted)
                UNION ALL (SELECT * FROM persisted EXCEPT ALL SELECT * FROM candidate))""").fetchone()[0]
        finally:
            db.unregister('persisted')
    try:
        if table.current_snapshot() is None or not same():
            write = table.append if table.current_snapshot() is None else table.overwrite
            write(arrow, snapshot_properties={'uci.sha256': SHA})
            ensure(same(), 'Read-back mismatch: '+name)
    finally:
        db.unregister('candidate')
    files = list(table.scan().plan_files())
    info = dict(name=name, rows=sum(f.file.record_count for f in files),
                bytes=sum(f.file.file_size_in_bytes for f in files), files=len(files),
                snapshot=str(table.current_snapshot().snapshot_id))
    ensure(info['rows']==len(arrow), 'Bad Iceberg row count')
    print(name, info['rows'], info['files'], 'Parquet files',flush=True)
    return table,info


GOLD = {
    'energy_daily': """select meter_id,month_id,cast(ts as date) as day,
        count(*) as slots,countif(eligible) as valid_slots,
        sum(energy_kwh) filter(where eligible) as kwh,
        max(power_kw) filter(where eligible) as peak_kw,
        countif(is_alert) as alerts,countif(power_kw=0) as zeros
        from silver group by all order by 1,3""",
    'energy_monthly': """select meter_id,month_id,sum(kwh) as kwh,max(peak_kw) as peak_kw,
        sum(valid_slots)::bigint as valid_slots,sum(alerts)::bigint as alerts,
        sum(zeros)::bigint as zeros from energy_daily group by all order by 1,2""",
    'peak_hour_analysis': """select meter_id,month_id,hour(ts) as hr,sum(energy_kwh) as kwh
        from silver where eligible group by all order by 1,2,3""",
    'meter_statistics': """select meter_id, sum(kwh) as kwh, max(peak_kw) as peak_kw,
        sum(valid_slots)::bigint as valid_slots, sum(alerts)::bigint as alerts
        from energy_monthly group by all order by 1""",
    'anomaly_summary': """select meter_id,month_id,countif(is_alert and power_kw=0) as zero_alerts,
        countif(is_alert and power_kw>0) as high_alerts
        from silver group by all order by 1,2""",
    'data_quality_report': """select month_id,count(*) as slots,countif(not eligible) as dst,
        countif(power_kw=0) as zeros,count(distinct meter_id) as meters,
        count(*)-count(distinct (meter_id,ts)) as duplicates
        from silver group by all order by 1"""
}


def timed(fn):
    start = time.perf_counter()
    value = fn()
    return value, round((time.perf_counter() - start)*1000,2)


def run(export=False, clickhouse=False):
    start = time.perf_counter()
    cpu = time.process_time()
    s3, catalog = storage()
    raw = SOURCE.read_bytes()
    ensure(hashlib.sha256(raw).hexdigest()==SHA, 'Unexpected source checksum')
    key = 'bronze/'+SHA+'.csv'
    s3.put_object(Bucket=BUCKET,Key=key,Body=raw,ContentType='text/csv')
    del raw
    blob = s3.get_object(Bucket=BUCKET,Key=key)['Body'].read()
    ensure(hashlib.sha256(blob).hexdigest()==SHA, 'MinIO CSV checksum mismatch')
    staged = WORK/'source.csv'
    staged.write_bytes(blob)
    del blob
    pa.set_cpu_count(2)
    pa.set_io_thread_count(2)
    db = duckdb.connect(config={'memory_limit':'256MB','threads':2,
                                'temp_directory':(WORK/'scratch').as_posix()})
    tables = []
    def save(name, sql, partition=False):
        arrow = db.sql(sql).fetch_arrow_table()
        table,info = publish(catalog,name,arrow,db,partition)
        tables.append(info)
        db.register(name,table.scan().to_arrow())
        return table

    db.read_csv(str(staged), header=True, all_varchar=True).create_view('raw_csv')
    save('bronze','select * from raw_csv')
    db.register('limits_kw',pa.Table.from_pylist(list(thresholds())))
    silver = save('silver',"""
        with typed as (select meter_id,source_local_time::timestamp as ts,
            power_kw::decimal(20,15) as power_kw,split,source_day_quality='regular' as eligible
            from bronze)
        select meter_id,ts,strftime(ts,'%Y-%m') as month_id,power_kw,
            power_kw*0.25 as energy_kwh,split,eligible,
            eligible and (power_kw=0 or power_kw>threshold::decimal(38,28)) as is_alert
        from typed join limits_kw using(meter_id) where hour(ts)=hr order by 3,1,2""",True)
    quality = validate(db)
    for name,sql in GOLD.items():
        save(name,sql)
    ensure(db.sql('select count(*) from energy_daily').fetchone()[0]==3620, 'Incomplete days')
    ensure(db.sql("""select sum(energy_kwh) filter(where eligible) =
        (select sum(kwh) from energy_monthly) and countif(is_alert)=
        (select sum(high_alerts+zero_alerts) from anomaly_summary) from silver""").fetchone()[0],
        'Gold totals differ')
    monthly = db.sql("""
        with peaks as (select meter_id,month_id,hr from peak_hour_analysis
            qualify row_number() over(partition by meter_id,month_id order by kwh desc,hr)=1)
        select meter_id,month_id,round(kwh,6)::double as kwh,round(peak_kw,6)::double as peak_kw,
            valid_slots,alerts,zeros,hr as peak_hour from energy_monthly join peaks
            using(meter_id,month_id) order by 1,2""").fetch_arrow_table().to_pylist()
    ensure(len(monthly)==120, 'Missing months')
    db.sql("copy silver to '"+(WORK/'silver.parquet').as_posix().replace("'","''")+
           "' (format parquet,compression zstd)")
    flat = WORK/'silver.parquet'
    db.read_parquet(str(flat)).create_view('flat')
    bench = {}
    for label,query in [('csv',"""select sum(power_kw::double) from raw_csv
                             where source_local_time like '2014-06-%'"""),
                        ('parquet',"select sum(power_kw::double) from flat where month_id='2014-06'")]:
        value,bench[label] = timed(lambda:db.sql(query).fetchone()[0])
        if label=='csv':
            reference=value
        ensure(abs(value-reference)<1e-5,'Benchmark sum mismatch')
    filt=EqualTo('month_id','2014-06')
    for label,condition in [('iceberg_all',None),('iceberg_month',filt)]:
        scan=silver.scan(selected_fields=('month_id','power_kw'),**({'row_filter':condition} if condition else {}))
        def scan_sum():
            db.register('probe',scan.to_arrow())
            return db.sql("select sum(power_kw::double) from probe where month_id='2014-06'").fetchone()[0]
        value,bench[label]=timed(scan_sum)
        ensure(abs(value-reference)<1e-5,'Iceberg sum mismatch')
    ensure(len(list(silver.scan(row_filter=filt).plan_files()))==1,'Expected partition pruning')
    report = dict(source_sha256=SHA,quality=quality,tables=tables,monthly=monthly,
                  source_bytes=SOURCE.stat().st_size, parquet_bytes=flat.stat().st_size,
                  timings_ms=bench, model_id=alerts.frozen()[3])
    if clickhouse:
        from .serving import sync
        report['reconciliation']=sync(monthly,db)
    db.close()
    peak=getattr(psutil.Process().memory_info(),'peak_wset',None)
    if os.name=='posix':
        import resource
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    report.update(built_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                  seconds=round(time.perf_counter()-start,2),cpu_seconds=round(time.process_time()-cpu,2),
                  peak_rss=peak)
    dest=WORK/'gold.json'
    previous=WORK/'published.json'
    history=[]
    if previous.exists():
        history=json.loads(previous.read_text(encoding='utf-8')).get('history',[])
    history.append(dict(built_at=report['built_at'],seconds=report['seconds'],
                        snapshot=tables[1]['snapshot'],rows=quality['rows']))
    report['history']=history[-10:]
    paths=[dest]
    if clickhouse:
        paths.append(previous)
    if export:
        paths.append(EXPORT)
    for path in paths:
        path.parent.mkdir(exist_ok=True,parents=True)
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
        os.replace(tmp,path)
    print({k:v for k,v in report.items() if k not in ('monthly','tables')}, flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--export',action='store_true',help='Publish verified snapshot for Render')
    parser.add_argument('--clickhouse',action='store_true',help='Reconcile all keys and publish Gold')
    args=parser.parse_args()
    ensure(not args.export or args.clickhouse,'Reconcile before export')
    run(**vars(args))
