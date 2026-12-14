import smtplib
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.app import create_app
from api.auth import Accounts
from api.data import RUN_ID, coverage_days, to_ms


class CoverageTests(unittest.TestCase):
    def test_missing_duplicate_and_zero(self):
        start = datetime(2014, 1, 1)
        times = [to_ms(start) + n * 900000 for n in range(96)]
        # A zero-valued reading at midnight contributes the same slot as any other reading.
        observed = [(s, 0 if s == times[0] else 12) for s in times[:92]]
        observed += [observed[0]]
        slots = {s for s, power in observed}
        day, = coverage_days('MT_002', RUN_ID, start, start + timedelta(days=1),
                             slots, times[-1] + 900000)
        self.assertEqual((day['received'], day['expected'], day['pending']), (92, 96, []))
        self.assertEqual(day['missing'], ['23:00', '23:15', '23:30', '23:45'])

    def test_watermark_boundary_dst_and_scope(self):
        start = datetime(2014, 3, 29, 23, 30)
        regular, dst = coverage_days('MT_002', RUN_ID, start, start + timedelta(hours=1),
                                     set(), to_ms(start) + 900000)
        self.assertEqual((regular['missing'], regular['pending']), (['23:30'], ['23:45']))
        self.assertEqual((dst['status'], dst['expected']), ('dst', 0))
        outside, = coverage_days('MT_002', 'w13-demo-x', start, start + timedelta(minutes=15), set(), -1)
        self.assertEqual(outside['status'], 'outside_replay')


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.accounts = Accounts(Path(folder.name) / 'accounts.db')
        self.client = TestClient(create_app(self.accounts, object()))
        self.addCleanup(self.client.close)
        self.form = {'username': 'customer', 'email': 'customer@example.test'}
        self.credentials = {'username': 'customer', 'password': 'a long password'}

    def register(self):
        return self.client.post('/auth/register', json=self.form)

    @patch('api.registration.send_confirmation')
    def test_register_confirm_once_and_permissions(self, send):
        self.assertEqual(self.register().status_code, 202)
        self.assertEqual(self.register().status_code, 202)
        send.assert_called_once()
        self.assertEqual(self.client.post('/auth/login', json=self.credentials).status_code, 401)
        body = dict(token=send.call_args.args[2], password=self.credentials['password'])
        self.assertEqual(self.client.post('/auth/confirm', json=body).status_code, 204)
        self.assertEqual(self.client.post('/auth/confirm', json=body).status_code, 400)
        token = self.client.post('/auth/login', json=self.credentials).json()['access_token']
        headers = {'Authorization': 'Bearer ' + token}
        self.assertEqual(self.client.get('/auth/me', headers=headers).json()['meters'], [])
        self.assertEqual(self.client.get('/meters/MT_002/coverage', headers=headers).status_code, 404)

    @patch('api.registration.send_confirmation')
    def test_expiry_and_mail_failure_retry(self, send):
        send.side_effect = smtplib.SMTPException('mail failure')
        self.assertEqual(self.register().status_code, 503)
        send.side_effect = None
        self.assertEqual(self.register().status_code, 202)
        body = dict(token=send.call_args.args[2], password=self.credentials['password'])
        with self.accounts.connect() as db:
            db.execute('UPDATE registrations SET created=0')
        self.assertEqual(self.client.post('/auth/confirm', json=body).status_code, 400)
        self.assertEqual(self.register().status_code, 202)
        self.assertNotEqual(send.call_args.args[2], body['token'])
        self.assertEqual(self.client.post('/auth/register', json={**self.form,'role':'admin'}).status_code, 422)
