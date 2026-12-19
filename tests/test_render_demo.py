import os
import secrets
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.app import create_app
from api.auth import Accounts
from api.demo import create_demo
from api.hosted import create_hosted, initial_accounts
from api.snapshot import Snapshot, build
from scripts.render_hashes import generate


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        path = Path(folder.name) / 'snapshot.db'
        build(path)
        cls.snapshot = Snapshot(path)
        with patch('api.demo.Snapshot', return_value=Snapshot(path)):
            app = create_demo()
        cls.addClassCleanup(app.state.guest_directory.cleanup)
        cls.client = TestClient(app)
        cls.addClassCleanup(cls.client.close)

    def guest(self):
        res = self.client.post('/auth/guest')
        self.assertEqual(res.status_code, 200)
        return {'Authorization': 'Bearer ' + res.json()['access_token']}

    def test_hosted_requires_both_hashes(self):
        for value in ['', '{}', '{"admin_dien":"abc","demo_dien":"xyz"}']:
            with patch.dict(os.environ, ENERGY_RENDER_HASHES=value):
                with self.assertRaises(RuntimeError):
                    initial_accounts()

    def test_inbox_respects_grants_and_keeps_reviews_personal(self):
        with tempfile.TemporaryDirectory() as folder:
            accounts = Accounts(Path(folder) / 'inbox.db')
            password = secrets.token_urlsafe(16)
            accounts.create('owner', password, 'admin')
            accounts.create('reader', password, meters=['MT_003'])
            with TestClient(create_app(accounts, self.snapshot)) as client:
                def login(name):
                    return {'Authorization': 'Bearer ' + accounts.login(name, password)}

                self.assertEqual(client.get('/alerts').status_code, 401)
                owner, reader = login('owner'), login('reader')
                all_rows = client.get('/alerts', headers=owner).json()
                self.assertEqual(len(all_rows['meters']), 20)
                self.assertEqual(len(all_rows['items']), 365)
                self.assertEqual({r['reason'] for r in all_rows['items']}, {'zero', 'high'})
                rows = client.get('/alerts?meter_id=MT_021', headers=reader).json()
                self.assertEqual(rows['meters'], ['MT_003'])
                self.assertEqual(rows['items'], [r for r in all_rows['items'] if r['meter_id']=='MT_003'])
                self.assertEqual(len(rows['items']), 200)
                stamp = rows['items'][0]['window_start_ms']
                url = f'/meters/MT_003/alerts/{stamp}/review'
                payload = {'version': 0, 'note': 'private'}
                self.assertEqual(client.put(url, headers=reader, json=payload).status_code, 200)
                updated = client.get('/alerts', headers=reader).json()['items'][0]
                self.assertTrue(updated['acknowledged_at'])
                self.assertNotIn('note', updated)
                self.assertEqual(client.get('/alerts', headers=owner).json(), all_rows)
                accounts.grant('reader', 'MT_003', False)
                self.assertEqual(client.get('/alerts', headers=reader).json(), {'items': [], 'meters': []})
                self.assertEqual(client.put(url, headers=reader, json=payload).status_code, 404)
                accounts.grant('reader', 'MT_002', True)
                self.assertEqual(client.get('/alerts', headers=reader).json(),
                                 {'items': [], 'meters': ['MT_002']})

    def test_hosted_isolation_and_recreation(self):
        passwords = {name: secrets.token_urlsafe(18) for name in ['admin_dien','demo_dien']}
        env = generate(passwords)
        for first in (True, False):
            with patch('api.hosted.Snapshot', return_value=self.snapshot), patch.dict(os.environ, ENERGY_RENDER_HASHES=env):
                app = create_hosted()
            self.addCleanup(app.state.hosted_directory.cleanup)
            with TestClient(app) as client:
                for path in ['/auth/guest','/auth/register','/auth/confirm']:
                    self.assertEqual(client.post(path).status_code, 404)
                def login(name):
                    auth = client.post('/auth/login', json={'username': name,'password':passwords[name]})
                    return {'Authorization':'Bearer ' + auth.json()['access_token']}
                admin = login('admin_dien')
                customer = login('demo_dien')
                catalog = client.get('/admin/users',headers=admin).json()
                self.assertEqual([r['username'] for r in catalog['items']], ['demo_dien'])
                self.assertEqual(client.get('/admin/users',headers=customer).status_code,403)
                self.assertEqual(client.get('/auth/me',headers=customer).json()['meters'],['MT_002','MT_003'])
                self.assertEqual(len(client.get('/auth/me',headers=admin).json()['meters']),20)
                if first:
                    result = client.put('/admin/users/demo_dien/access',headers=admin,json={
                        'active':True, 'meters':['MT_004'], 'expected_active':True,
                        'expected_meters':['MT_002','MT_003']})
                    self.assertEqual(result.status_code,204)
                    self.assertEqual(client.get('/meters/MT_004',headers=customer).status_code,200)
                    self.assertEqual(client.get('/meters/MT_002',headers=customer).status_code,404)
                    previous = customer
                else:
                    self.assertEqual(client.get('/auth/me',headers=previous).status_code,401)

    def test_separate_routes_and_logout(self):
        with patch.dict('os.environ', RENDER_GIT_COMMIT='a' * 40):
            self.assertEqual(self.client.get('/health').json()['commit'], 'a' * 40)
        with tempfile.TemporaryDirectory() as folder:
            private = create_app(Accounts(Path(folder) / 'test.db'), object())
            self.assertNotIn('/auth/guest', private.openapi()['paths'])
        paths = self.client.get('/openapi.json').json()['paths']
        self.assertFalse(any(p.startswith('/admin/') for p in paths))
        for path in ('/auth/login', '/auth/register', '/auth/confirm'):
            self.assertNotIn(path, paths)
        self.assertEqual(self.client.get('/summary').status_code, 401)
        headers = self.guest()
        result = self.client.get('/meters', headers=headers).json()
        self.assertEqual(len(result['items']), 20)
        self.assertEqual(result['metadata']['run_id'], 'uci-snapshot-v1')
        self.assertEqual(self.client.post('/auth/logout', headers=headers).status_code, 204)
        self.assertEqual(self.client.get('/summary', headers=headers).status_code, 401)

    def test_coverage_zero_and_private_reviews(self):
        a, b = self.guest(), self.guest()
        period = '?start=2014-06-01&end=2014-06-02'
        def get(route, who=a):
            return self.client.get('/meters/MT_003/' + route + period, headers=who).json()['items']
        self.assertEqual(get('coverage')[0]['received'], 96)
        alerts = [r for r in get('alerts') if r['reason'] == 'zero']
        self.assertEqual(len(alerts), 8)
        stamp = alerts[0]['window_start_ms']
        url = f'/meters/MT_003/alerts/{stamp}/review'
        result = self.client.put(url, headers=a, json={'version': 0, 'note': 'private'})
        self.assertEqual(result.status_code, 200)
        self.assertIn('private', [r['note'] for r in get('alerts')])
        self.assertNotIn('private', [r['note'] for r in get('alerts', b)])

    def test_week_totals_dst_and_pagination(self):
        h = self.guest()
        def read(url):
            return self.client.get('/meters/MT_002/' + url, headers=h).json()
        week = read('weekly-comparison?week=2014-06-09')
        self.assertEqual(round(Decimal(week['percent']), 2), Decimal('7.76'))
        self.assertEqual(read('weekly-comparison?week=2014-03-24')['status'], 'dst')
        self.assertEqual(read('summary?start=2014-03-30&end=2014-03-31')['items'], [])
        self.assertEqual(read('summary')['items'][0]['windows'], 96)
        first = read('readings?limit=1')
        second = read('readings?after_ms=' + str(first['next_after_ms']))
        self.assertEqual(len(second['items']), 95)
        self.assertIsNone(second['next_after_ms'])
