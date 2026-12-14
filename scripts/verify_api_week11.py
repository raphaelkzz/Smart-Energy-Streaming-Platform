"""Real HTTP -> FastAPI -> read-only ClickHouse checks against original UCI.

Uses temporary local accounts; never writes credentials/tokens to evidence.
Does not replay Kafka, edit source data, or modify the week-10 model.
"""
import argparse
import csv
import hashlib
import json
import secrets
import socket
import sys
import tempfile
import threading
import time
import urllib.error
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path

import httpx
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from api.app import create_app
from api.auth import Accounts, token_hash
from api.data import CONFIG, PLAN, ClickHouse, DataUnavailable


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    source = ROOT / PLAN['source_subset']
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert digest == PLAN['source_sha256'], 'UCI source changed'
    oracle = defaultdict(lambda: dict(windows=0, energy=Decimal(0), peak=Decimal(0)))
    samples = {}
    with localcontext() as ctx:
        ctx.prec = 60
        with source.open(encoding='utf-8', newline='') as handle:
            for row in csv.DictReader(handle):
                label, meter = row['source_local_time'], row['meter_id']
                power = Decimal(row['power_kw'])
                if label.startswith('2014-01-01 ') and meter in ('MT_002', 'MT_003'):
                    samples[meter, label] = power
                if row['source_day_quality'] == 'regular':
                    item = oracle[meter, label[:7]]
                    item['windows'] += 1
                    item['energy'] += power / 4
                    item['peak'] = max(item['peak'], power)
    checks = {}
    data = ClickHouse(json.loads(CONFIG.read_text(encoding='utf-8')))
    total = int(data.query('SELECT count() AS n FROM smart_energy.api_week11_windows', {})[0]['n'])
    assert total == 347520
    checks['verified_run_has_347520_windows'] = True
    # Probe permissions with non-mutating SELECT and a zero-row INSERT: no stored data can change.
    for name, sql in [
        ('reader_cannot_read_base_table', 'SELECT count() FROM smart_energy.research_records'),
        ('reader_cannot_insert', 'INSERT INTO smart_energy.research_records SELECT * FROM smart_energy.research_records WHERE 0')
    ]:
        try:
            data.query(sql, {})
            raise AssertionError(name + ' unexpectedly allowed')
        except DataUnavailable as exc:
            assert isinstance(exc.__cause__, urllib.error.HTTPError)
            message = exc.__cause__.read().decode()
            assert 'ACCESS_DENIED' in message or 'READONLY' in message, message
            checks[name] = True
    with tempfile.TemporaryDirectory(prefix='energy-week11-') as temporary:
        auth = Accounts(Path(temporary) / 'accounts.db')
        password = secrets.token_urlsafe(24)
        auth.create('admin',password,'admin')
        auth.create('alice',password,meters=['MT_002'])
        auth.create('bob',password,meters=['MT_003'])
        auth.create('empty',password)
        app = create_app(auth,data)
        # Bind before starting the thread to avoid a free-port race.
        sock = socket.socket()
        sock.bind(('127.0.0.1',0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app,log_level='error',access_log=False))
        thread = threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                if not thread.is_alive():
                    raise AssertionError('API server stopped')
                time.sleep(.05)
            assert server.started
            with httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=20) as client:
                def get(path, headers=None, **params):
                    response = client.get(path,headers=headers,params=params)
                    assert response.status_code == 200, (path,response.status_code,response.text)
                    return response.json()
                headers = {}
                for name in ['admin','alice','bob','empty']:
                    result = client.post('/auth/login',json={'username':name,'password':password})
                    assert result.status_code == 200
                    headers[name] = {'Authorization':'Bearer '+result.json()['access_token']}
                spec = get('/openapi.json')
                (out/'openapi.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')
                for path in ['/meters','/summary','/meters/MT_002/readings']:
                    assert client.get(path).status_code == 401
                checks['unauthenticated_denied'] = True
                for name,meter,other in [('alice','MT_002','MT_003'),('bob','MT_003','MT_002')]:
                    assert get('/meters',headers[name])['items'] == [{'meter_id':meter}]
                    for suffix in ['', '/readings','/summary']:
                        assert client.get('/meters/'+other+suffix,headers=headers[name]).status_code == 404
                    assert [r['meter_id'] for r in get('/summary',headers[name])['items']] == [meter]
                checks['two_customer_isolation_all_routes'] = True
                assert get('/meters',headers['empty'])['items'] == []
                assert get('/summary',headers['empty'])['items'] == []
                checks['no_grants_default_deny'] = True
                for method in [client.put,client.delete]:
                    assert method('/admin/users/alice/meters/MT_003',headers=headers['alice']).status_code == 403
                path = '/admin/users/alice/meters/MT_003'
                assert client.put(path,headers=headers['admin']).status_code == 204
                get('/meters/MT_003/readings',headers['alice'])
                assert client.delete(path,headers=headers['admin']).status_code == 204
                assert client.get('/meters/MT_003/readings',headers=headers['alice']).status_code == 404
                checks['admin_only_grants_and_immediate_revocation'] = True
                seen = {}
                pages = 0
                example = None
                with localcontext() as ctx:
                    ctx.prec = 60
                    for name in ['alice','bob']:
                        meter = 'MT_002' if name == 'alice' else 'MT_003'
                        after = -1
                        while True:
                            result = get('/meters/'+meter+'/readings',headers[name],limit=37,after_ms=after)
                            pages += 1
                            if example is None:
                                example = result
                            for item in result['items']:
                                key = item['meter_id'],item['source_local_time']
                                assert key not in seen
                                assert Decimal(item['power_kw']) == samples[key]
                                assert abs(Decimal(item['energy_kwh'])-samples[key]/4) <= Decimal('1e-20')
                                seen[key] = True
                            after = result['next_after_ms']
                            if after is None:
                                break
                    assert set(seen) == set(samples)
                    comparisons = []
                    for month in range(1,7):
                        start,end = f'2014-{month:02d}-01',f'2014-{month+1:02d}-01'
                        result = get('/summary',headers['admin'],start=start,end=end)
                        assert len(result['items']) == 20
                        for item in result['items']:
                            expected = oracle[item['meter_id'],start[:7]]
                            delta = abs(Decimal(item['energy_kwh'])-expected['energy'])
                            assert item['windows'] == expected['windows']
                            assert delta <= Decimal('1e-20'), delta
                            assert abs(Decimal(item['peak_power_kw'])-expected['peak']) <= Decimal('1e-20')
                            comparisons.append(dict(meter_id=item['meter_id'],month=start[:7],
                                windows=item['windows'],energy_kwh=item['energy_kwh'],absolute_difference=str(delta)))
                checks['paginated_192_source_readings_exact'] = True
                checks['all_120_monthly_meter_summaries_match_uci'] = True
                no_dst = get('/summary',headers['alice'],start='2014-03-30',end='2014-03-31')
                with_dst = get('/summary',headers['alice'],start='2014-03-30',end='2014-03-31',include_dst='true')
                assert no_dst['items'] == [] and with_dst['items'][0]['windows'] == 96
                dst_readings = get('/meters/MT_002/readings',headers['alice'],start='2014-03-30',end='2014-03-31')
                assert all(not item['consumption_evaluation_eligible'] for item in dst_readings['items'])
                checks['dst_flagged_and_excluded_by_default'] = True
                for params in [{'limit':1001},{'start':'2014-01-01T00:00:00Z'},
                               {'end':'2014-03-01'},{'after_ms':-2}]:
                    assert client.get('/meters/MT_002/readings',headers=headers['alice'],params=params).status_code == 422
                checks['range_and_page_validation'] = True
                assert client.get('/meters',headers={'Authorization':headers['alice']['Authorization']+'tamper'}).status_code == 401
                with auth.connect() as db:
                    db.execute('UPDATE sessions SET expires_at=0 WHERE token_hash=?',
                               (token_hash(headers['bob']['Authorization'][7:]),))
                assert client.get('/meters',headers=headers['bob']).status_code == 401
                assert client.post('/auth/logout',headers=headers['alice']).status_code == 204
                assert client.get('/meters',headers=headers['alice']).status_code == 401
                checks['tampered_expired_logged_out_sessions_denied'] = True
                (out/'summary_comparison.json').write_text(json.dumps(comparisons,indent=2),encoding='utf-8')
                (out/'readings_example.json').write_text(json.dumps(example,indent=2),encoding='utf-8')
        finally:
            server.should_exit = True
            thread.join(timeout=20)
            sock.close()
            assert not thread.is_alive(), 'Test API did not stop'
    report = dict(completed_at_utc=datetime.now(timezone.utc).isoformat(),status='passed',
        source_sha256=digest, transport='real HTTP on loopback -> Uvicorn/FastAPI -> existing ClickHouse',
        checks=checks,monthly_groups=len(comparisons),summary_windows=sum(x['windows'] for x in comparisons),
        all_windows_in_view=total,readings_compared=len(seen),pages_checked=pages,
        maximum_energy_difference=str(max(Decimal(x['absolute_difference']) for x in comparisons)),
        no_credentials_in_evidence=True,temporary_accounts_removed=True,
        did_not_rerun_streaming=True)
    report['files_sha256'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.glob('*.json')}
    (out/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True, help='New evidence directory (must not exist)')
    run(parser.parse_args().out)
