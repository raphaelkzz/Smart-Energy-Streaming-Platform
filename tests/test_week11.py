import json
import secrets
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

from api.app import create_app
from api.auth import Accounts, token_hash
from api.data import ClickHouse, DataUnavailable, source_label, to_ms


class FakeData:
    def __init__(self):
        self.calls = []

    def readings(self, meter, *args):
        self.calls.append([meter])
        return {'items': [], 'next_after_ms': None}

    def summary(self, meters, *args):
        self.calls.append(meters)
        return [dict(meter_id=m,windows=1,energy_kwh='1',peak_power_kw='4') for m in meters]


class TestWeek11(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.accounts = Accounts(Path(self.temp.name) / 'auth.db')
        self.password = secrets.token_urlsafe(24)
        for name, role, meters in [('alice','customer',['MT_002']), ('bob','customer',['MT_003']),
                                   ('empty','customer',[]), ('admin','admin',[])]:
            self.accounts.create(name, self.password, role, meters)
        self.data = FakeData()
        self.client = TestClient(create_app(self.accounts, self.data))
        self.addCleanup(self.client.close)
        self.alice = self.headers('alice')

    def headers(self, name):
        return {'Authorization': 'Bearer ' + self.accounts.login(name, self.password)}

    def get(self, path, headers=None, **kw):
        return self.client.get(path, headers=headers if headers is not None else self.alice, **kw)

    def test_all_data_routes_require_login(self):
        for path in ['/auth/me', '/meters', '/meters/MT_002', '/summary',
                     '/meters/MT_002/readings', '/meters/MT_002/summary']:
            self.assertEqual(self.get(path, {}).status_code, 401, path)
        self.assertEqual(self.data.calls, [])

    def test_login_wrong_unknown_and_success(self):
        for name in ['alice', 'unknown']:
            response = self.client.post('/auth/login', json={'username': name, 'password': 'wrong'})
            self.assertEqual(response.status_code, 401)
            self.assertNotIn(name, response.text)
        response = self.client.post('/auth/login', json={'username':'alice','password':self.password})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['expires_in'], 1800)

    def test_password_and_session_are_hashed(self):
        with self.accounts.connect() as db:
            password_hash = db.execute("SELECT password_hash FROM users WHERE username='alice'").fetchone()[0]
            stored = db.execute('SELECT token_hash FROM sessions').fetchone()[0]
        self.assertTrue(password_hash.startswith('$argon2id$'))
        self.assertNotEqual(password_hash, self.password)
        self.assertEqual(stored, token_hash(self.alice['Authorization'][7:]))

    def test_tampered_expired_and_logged_out_session(self):
        self.assertEqual(self.get('/meters', {'Authorization':self.alice['Authorization']+'x'}).status_code,401)
        with self.accounts.connect() as db:
            db.execute('UPDATE sessions SET expires_at=?', (time.time()-1,))
        self.assertEqual(self.get('/meters').status_code,401)
        self.alice = self.headers('alice')
        self.assertEqual(self.client.post('/auth/logout',headers=self.alice).status_code,204)
        self.assertEqual(self.get('/meters').status_code,401)

    def test_two_users_are_isolated(self):
        for name, expected in [('alice','MT_002'),('bob','MT_003')]:
            headers = self.headers(name)
            self.assertEqual(self.get('/meters',headers).json()['items'],[{'meter_id':expected}])
            self.assertEqual([r['meter_id'] for r in self.get('/summary',headers).json()['items']],[expected])

    def test_no_grants_default_deny(self):
        headers = self.headers('empty')
        self.assertEqual(self.get('/meters',headers).json()['items'],[])
        self.assertEqual(self.get('/summary',headers).json()['items'],[])
        self.assertEqual(self.get('/meters/MT_002/readings',headers).status_code,404)

    def test_cross_meter_paths_never_query_data(self):
        for suffix in ['', '/readings', '/summary']:
            self.assertEqual(self.get('/meters/MT_003'+suffix).status_code,404)
            self.assertEqual(self.get('/meters/MT_999'+suffix).status_code,404)
        self.assertEqual(self.data.calls,[])

    def test_customer_cannot_change_grants(self):
        for method in [self.client.put,self.client.delete]:
            self.assertEqual(method('/admin/users/alice/meters/MT_003',headers=self.alice).status_code,403)
        self.assertEqual(self.accounts.allowed({'username':'alice','role':'customer'}),['MT_002'])

    def test_admin_grant_revoke_take_effect_in_existing_session(self):
        headers = self.headers('admin')
        path = '/admin/users/alice/meters/MT_003'
        self.assertEqual(self.client.put(path,headers=headers).status_code,204)
        self.assertEqual(self.get('/meters/MT_003/readings').status_code,200)
        self.assertEqual(self.client.delete(path,headers=headers).status_code,204)
        self.assertEqual(self.get('/meters/MT_003/readings').status_code,404)
        self.assertEqual(self.client.put('/admin/users/alice/meters/MT_999',headers=headers).status_code,404)

    def test_admin_catalog_and_summary(self):
        headers = self.headers('admin')
        self.assertEqual(len(self.get('/meters',headers).json()['items']),20)
        self.assertEqual(len(self.get('/summary',headers).json()['items']),20)

    def test_disabled_account_and_password_reset_invalidate_session(self):
        with self.accounts.connect() as db:
            db.execute("UPDATE users SET active=0 WHERE username='alice'")
        self.assertEqual(self.get('/meters').status_code,401)
        self.assertIsNone(self.accounts.login('alice',self.password))
        with self.accounts.connect() as db:
            db.execute("UPDATE users SET active=1 WHERE username='alice'")
        self.accounts.password('alice','a new long password')
        self.assertEqual(self.get('/meters').status_code,401)
        self.assertIsNone(self.accounts.login('alice',self.password))

    def test_limits_and_dates(self):
        for params in [{'limit':0},{'limit':1001},{'after_ms':-2},
                       {'start':'2014-01-01T00:00:00Z'}, {'end':'2014-01-01'},
                       {'end':'2014-03-01'}, {'start':'2013-12-31'},
                       {'start':'2014-01-01T00:01:00'}]:
            self.assertEqual(self.get('/meters/MT_002/readings',params=params).status_code,422,params)
        self.assertEqual(self.data.calls,[])

    def test_sql_like_meter_cannot_bypass_authorization(self):
        self.assertEqual(self.get("/meters/MT_002' OR 1=1--/readings").status_code,404)
        self.assertEqual(self.data.calls,[])

    def test_unrecognized_body_role_and_password_not_echoed(self):
        response = self.client.post('/auth/login',json={'username':'alice','password':self.password,'role':'admin'})
        self.assertEqual(response.status_code,422)
        self.assertNotIn(self.password,response.text)

    def test_login_throttled(self):
        for _ in range(10):
            self.assertEqual(self.client.post('/auth/login',json={'username':'alice','password':'bad'}).status_code,401)
        self.assertEqual(self.client.post('/auth/login',json={'username':'alice','password':'bad'}).status_code,429)

    def test_backend_errors_are_sanitized(self):
        with patch.object(self.data,'readings',side_effect=DataUnavailable('secret-db-password')):
            response = self.get('/meters/MT_002/readings')
        self.assertEqual(response.status_code,503)
        self.assertNotIn('secret-db-password',response.text)

    def test_auth_survives_restart(self):
        other = TestClient(create_app(Accounts(self.accounts.path),self.data))
        with other:
            self.assertEqual(other.get('/auth/me',headers=self.alice).json()['username'],'alice')

    def test_no_cache_and_documented_security(self):
        self.assertEqual(self.get('/meters').headers['cache-control'],'no-store')
        spec = self.client.get('/openapi.json').json()
        self.assertTrue(spec['paths']['/summary']['get']['security'])
        self.assertTrue(spec['paths']['/admin/users/{username}/meters/{meter_id}']['put']['security'])

    def test_time_mapping_roundtrip_across_dst(self):
        for label in ['2014-01-01 00:00:00','2014-03-30 01:15:00','2014-06-30 23:45:00']:
            self.assertEqual(source_label(to_ms(datetime.fromisoformat(label))),label)

    def test_invalid_account_input(self):
        for name,password,role,meters in [('bad name',self.password,'customer',[]),
                    ('valid','short','customer',[]),('valid',self.password,'superuser',[]),
                    ('valid',self.password,'customer',['MT_999'])]:
            with self.assertRaises(ValueError):
                self.accounts.create(name,password,role,meters)


class TestWeek11Query(unittest.TestCase):
    def test_values_bound_not_interpolated(self):
        adapter = ClickHouse({'url':'http://127.0.0.1:8123','user':'reader','password':'test-only'})
        with patch('urllib.request.urlopen') as fetch:
            fetch.return_value.__enter__.return_value.read.return_value = b'{"data":[]}'
            malicious = "MT_002' OR 1=1--"
            adapter.summary([malicious],datetime(2014,1,1),datetime(2014,1,2),False)
            request = fetch.call_args.args[0]
            self.assertNotIn(malicious,request.data.decode())
            self.assertEqual(parse_qs(urlparse(request.full_url).query)['param_meter0'],[malicious])
            self.assertIn('api_week11_windows',request.data.decode())

    def test_pagination_and_dst_marker(self):
        adapter = ClickHouse({})
        stamp = to_ms(datetime(2014,3,30,1))
        records = [dict(meter_id='MT_002',window_start_ms=str(stamp+i*900000),
                        window_end_ms=str(stamp+(i+1)*900000),power_kw='4',energy_kwh='1',reading_count='1') for i in range(3)]
        with patch.object(adapter,'query',return_value=records):
            page = adapter.readings('MT_002',datetime(2014,3,30),datetime(2014,3,31),-1,2)
        self.assertEqual(len(page['items']),2)
        self.assertEqual(page['next_after_ms'],stamp+900000)
        self.assertFalse(page['items'][0]['consumption_evaluation_eligible'])


if __name__ == '__main__':
    unittest.main()
