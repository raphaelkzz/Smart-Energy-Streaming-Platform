"""Run against a disposable local PostgreSQL server with ENERGY_TEST_PG set."""
import os
import secrets
import tempfile
import time
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.hosted import create_hosted
from api.snapshot import Snapshot, build
from scripts.render_hashes import generate


@unittest.skipUnless(os.getenv('ENERGY_TEST_PG'), 'Requires local PostgreSQL')
class RestartTest(unittest.TestCase):
    def test_persistent_accounts_and_browser(self):
        import psycopg
        from psycopg.conninfo import conninfo_to_dict, make_conninfo

        url = os.environ['ENERGY_TEST_PG']
        config = conninfo_to_dict(url)
        self.assertEqual(config['host'], '127.0.0.1')
        self.assertEqual(config['dbname'], 'energy_ci')
        name = 'test_' + secrets.token_hex(8)
        stack = ExitStack()
        self.addCleanup(stack.close)
        db = stack.enter_context(psycopg.connect(url, autocommit=True))
        db.execute('CREATE DATABASE ' + name)
        stack.callback(db.execute, 'DROP DATABASE ' + name)
        path = Path(stack.enter_context(tempfile.TemporaryDirectory())) / 'data.db'
        build(path)
        stack.enter_context(patch('api.hosted.Snapshot', return_value=Snapshot(path)))
        passwords = {k: secrets.token_urlsafe(20) for k in ['admin_dien', 'demo_dien']}
        stack.enter_context(patch.dict(os.environ, ENERGY_RENDER_HASHES=generate(passwords),
                                     ENERGY_DATABASE_URL=make_conninfo(url, dbname=name)))
        web = {'X-Energy-Client': 'web'}
        customer = dict(username='new_customer', password=secrets.token_urlsafe(18))
        with TestClient(create_hosted(), base_url='https://testserver') as c:
            body = dict(username='admin_dien', password=passwords['admin_dien'], remember=True)
            self.assertEqual(c.post('/auth/browser', json=body).status_code, 403)
            res = c.post('/auth/browser', json=body, headers=web)
            self.assertTrue(res.json()['persistent'])
            for flag in ('HttpOnly', 'Secure', 'Max-Age=604800', 'SameSite=strict'):
                self.assertIn(flag, res.headers['set-cookie'])
            jar = c.cookies
            admin = {'X-Energy-Session': res.json()['session']}
            self.assertEqual(c.get('/admin/users').status_code, 401)
            self.assertEqual(c.post('/admin/users', headers=admin, json=customer).status_code, 201)
            for username, old in [('new_customer', []), ('demo_dien', ['MT_002', 'MT_003'])]:
                access = dict(active=True, expected_active=True, meters=['MT_003'], expected_meters=old)
                response = c.put(f'/admin/users/{username}/access', headers=admin, json=access)
                self.assertEqual(response.status_code, 204)
            token = c.post('/auth/login', json=customer).json()['access_token']
            reader = {'Authorization': 'Bearer ' + token}
            stamp = c.get('/alerts', headers=reader).json()['items'][0]['window_start_ms']
            url = f'/meters/MT_003/alerts/{stamp}/review'
            review = c.put(url, headers=reader, json=dict(version=0, note='Riêng', status='abnormal', message='Kiểm tra'))
            self.assertEqual(review.status_code, 200)
            instance = c.get('/health').json()['instance']
        with TestClient(create_hosted(), base_url='https://testserver') as c:
            self.assertNotEqual(c.get('/health').json()['instance'], instance)
            c.cookies.update(jar)
            self.assertEqual(c.get('/auth/session', headers=web).json()['session'], admin['X-Energy-Session'])
            users = c.get('/admin/users', headers=admin).json()['items']
            self.assertEqual([u['meters'] for u in users], [['MT_003'], ['MT_003']])
            self.assertEqual(c.post('/admin/users', headers=admin, json=customer).status_code, 409)
            self.assertTrue(c.get('/alerts', headers=reader).json()['items'][0]['acknowledged_at'])
            report, = c.get('/admin/alert-reports',headers=admin).json()['items']
            self.assertEqual(report['message'],'Kiểm tra')
            self.assertNotIn('Riêng',str(report))
            received = c.put('/admin/alert-reports/'+report['report_id']+'/receive',headers=admin)
            self.assertEqual(received.json()['received_by'],'admin_dien')
            feedback = c.get('/admin/alert-feedback',headers=admin).json()
            self.assertEqual(len(feedback['assignments']),2)
            self.assertEqual(feedback['items'][0]['status'],'abnormal')
            self.assertEqual(feedback['items'][0]['received_at'],received.json()['received_at'])
            self.assertNotIn('Riêng',str(feedback))
            self.assertEqual(c.get('/admin/alert-feedback',headers=reader).status_code,403)
            self.assertTrue(c.get('/alerts', headers=reader).json()['items'][0]['received_at'])
            with patch('api.auth.time.time', return_value=time.time() + 1805):
                self.assertEqual(c.get('/auth/me', headers=reader).status_code, 401)
                self.assertEqual(c.get('/auth/me', headers=admin).status_code, 200)
                self.assertEqual(c.post('/auth/login', json=customer).status_code, 200)
            self.assertEqual(c.post('/auth/logout', headers=admin).status_code, 204)
            c.cookies.update(jar)
            self.assertIsNone(c.get('/auth/session', headers=web).json())
