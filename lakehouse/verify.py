"""Independent CSV oracle, repeat ingestion check and isolated snapshot recovery drill."""
import csv
import json
from collections import defaultdict
from decimal import Decimal
from uuid import uuid4

from api import alerts
from .build import EXPORT, SOURCE, ensure, run
from .store import WORK, storage


def verify():
    expected=json.loads(EXPORT.read_text(encoding='utf-8'))
    before=json.loads((WORK/'gold.json').read_text(encoding='utf-8'))
    totals=defaultdict(lambda: [Decimal(0),0,0,0,[Decimal(0)]*24,0])
    model,protocol,k,_=alerts.frozen()
    with SOURCE.open(encoding='utf-8',newline='') as src:
        for r in csv.DictReader(src):
            t=r['source_local_time']
            slot=totals[(r['meter_id'],t[:7])]
            kw=Decimal(r['power_kw'])
            slot[5]+=kw==0
            if r['source_day_quality']=='regular':
                slot[0]+=kw/4
                slot[1]=max(slot[1],kw)
                slot[2]+=1
                slot[3]+=int(alerts.scorer.predict(model,protocol,k,r)[0])
                slot[4][int(t[11:13])]+=kw/4
    for report in (expected,before):
        ensure(len(totals)==len(report['monthly'])==120, 'Unexpected month count')
        for r in report['monthly']:
            key=(r['meter_id'],r['month_id'])
            kwh,kw,n,alarms,hours,zeros=totals[key]
            ensure(abs(float(kwh)-r['kwh'])<=0.000000501 and abs(float(kw)-r['peak_kw'])<=0.000000501
                and (n,alarms,hours.index(max(hours)),zeros)==(r['valid_slots'],r['alerts'],r['peak_hour'],r['zeros']),
                f'Oracle mismatch {key}')
    print('PASS: 120 monthly rows replicated from CSV with the original alert scorer')
    run()
    after=json.loads((WORK/'gold.json').read_text(encoding='utf-8'))
    ensure(before['tables']==after['tables'] and before['monthly']==after['monthly'],'Repeated import drift')
    print('PASS: 8 identical snapshots on repeated import')
    _,catalog=storage()
    rows=catalog.load_table('energy.energy_monthly').scan().to_arrow()
    name='energy.drill_'+uuid4().hex
    test=catalog.create_table(name,rows.schema)
    try:
        test.append(rows)
        original=test.current_snapshot().snapshot_id
        test.overwrite(rows.slice(0,1))
        ensure(len(test.scan().to_arrow())==1,'Drill setup failed')
        old=test.scan(snapshot_id=original).to_arrow()
        test.overwrite(old)
        ensure(test.scan().to_arrow().equals(rows),'Restore failed')
        print('PASS: restored all 120 rows from prior snapshot in isolated table')
    finally:
        catalog.purge_table(name)


if __name__=='__main__':
    verify()
