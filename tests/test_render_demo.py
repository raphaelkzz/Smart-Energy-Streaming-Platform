import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.app import create_app
from api.auth import Accounts
from api.demo import create_demo
from api.snapshot import Snapshot, build


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        path = Path(folder.name) / 'snapshot.db'
        build(path)
        with patch('api.demo.Snapshot', return_value=Snapshot(path)):
            app = create_demo()
        cls.addClassCleanup(app.state.guest_directory.cleanup)
        cls.client = TestClient(app)
        cls.addClassCleanup(cls.client.close)

    def guest(self):
        res = self.client.post('/auth/guest')
        self.assertEqual(res.status_code, 200)
        return {'Authorization': 'Bearer ' + res.json()['access_token']}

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
