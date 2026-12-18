"""Small verified Gold release. No storage credentials in the web container."""
import json

from .alerts import frozen
from .auth import METERS
from .data import ClickHouse, DataUnavailable, ROOT, PLAN, RUN_ID


def report(data):
    local = isinstance(data, ClickHouse) and data.run_id == RUN_ID
    path = ROOT / 'artifacts/lakehouse/published.json'
    if not local or not path.exists():
        path = ROOT / 'research/lakehouse/gold.json'
        local = False
    try:
        result = json.loads(path.read_text(encoding='utf-8'))
        actual = {(r['meter_id'],r['month_id']) for r in result['monthly']}
        expected = {(m,f'2014-{n:02}') for m in METERS for n in range(1,7)}
        if (result['source_sha256'] != PLAN['source_sha256'] or result['model_id'] != frozen()[3]
                or result['reconciliation'] != dict(flink_rows=347520,differences=0,monthly=120)
                or len(result['monthly'])!=120 or actual!=expected):
            raise DataUnavailable()
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise DataUnavailable() from exc
    result['storage'] = 'clickhouse' if local else 'snapshot'
    return result


def months(data, meter):
    release=report(data)
    rows=[r for r in release['monthly'] if r['meter_id']==meter]
    if release['storage']=='clickhouse':
        actual=data.query('SELECT * FROM smart_energy.lake_monthly WHERE meter_id={meter:String} ORDER BY month_id',
                          {'meter':meter})
        if rows!=actual:
            raise DataUnavailable()
        rows=actual
    return dict(items=rows,storage=release['storage'],built_at=release['built_at'])
