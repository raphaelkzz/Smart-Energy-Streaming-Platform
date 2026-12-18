import secrets
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from api.auth import Accounts, METERS


class AdminTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.accounts = Accounts(Path(tmp.name) / 'accounts.db')
        self.password = secrets.token_urlsafe(18)
        self.accounts.create('operator', self.password, role='admin')
        self.accounts.create('test.customer', self.password, meters=['MT_002'])
        self.client = TestClient(create_app(self.accounts, object()))
        self.addCleanup(self.client.close)
        self.admin = self.headers('operator')
        self.customer = self.headers('test.customer')
        self.path = '/admin/users/test.customer/access'
        self.body = dict(active=True, meters=['MT_003', 'MT_005'],
                         expected_active=True, expected_meters=['MT_002'])

    def headers(self, name):
        return {'Authorization': 'Bearer ' + self.accounts.login(name, self.password)}

    def save(self, **overrides):
        return self.client.put(self.path, headers=self.admin, json={**self.body, **overrides})

    def test_only_admin_can_use_all_management_routes(self):
        for verb, path, data in [('GET', '/admin/users', None),
                                 ('POST', '/admin/users', dict(username='new', password=self.password)),
                                 ('PUT', self.path, self.body)]:
            for headers, code in [({}, 401), (self.customer, 403)]:
                response = self.client.request(verb, path, headers=headers, json=data)
                self.assertEqual(response.status_code, code)
        self.assertEqual(self.client.put('/admin/users/operator/access', headers=self.admin,
                                         json=self.body).status_code, 404)

    def test_create_customer_only_no_password_leaks(self):
        data = dict(username='new.person', password=self.password)
        def create(**changes):
            return self.client.post('/admin/users', headers=self.admin, json={**data, **changes})
        self.assertEqual(create(role='admin').status_code, 422)
        self.assertEqual(create(password='short').status_code, 422)
        self.assertEqual(create().status_code, 201)
        self.assertEqual(create().status_code, 409)
        me = self.client.get('/auth/me', headers=self.headers('new.person')).json()
        self.assertEqual(me, dict(username='new.person', role='customer', meters=[]))
        with self.accounts.connect() as db:
            db.execute("INSERT INTO customer_emails VALUES('customer@example.test','test.customer')")
        result = self.client.get('/admin/users', headers=self.admin).json()
        self.assertEqual(result['meters'], list(METERS))
        self.assertEqual(result['items'], [
            dict(username='new.person', email=None, active=True, meters=[]),
            dict(username='test.customer', email='customer@example.test', active=True, meters=['MT_002'])])

    def test_replace_grants_for_logged_in_customer_and_reject_stale_save(self):
        self.assertEqual(self.save().status_code, 204)
        self.assertEqual(self.save(active=False).status_code, 409)
        self.assertEqual(self.client.get('/meters/MT_002', headers=self.customer).status_code, 404)
        self.assertEqual(self.client.get('/meters/MT_003', headers=self.customer).status_code, 200)
        self.assertEqual(self.client.get('/auth/me', headers=self.customer).json()['meters'], self.body['meters'])
        self.assertEqual(self.save(meters=[], expected_meters=self.body['meters']).status_code, 204)
        self.assertEqual(self.client.get('/auth/me', headers=self.customer).json()['meters'], [])

    def test_invalid_access_is_atomic(self):
        for changes in [dict(meters=['MT_002', 'other']), dict(meters=['MT_003'] * 2),
                        dict(active=1), dict(role='admin')]:
            self.assertEqual(self.save(**changes).status_code, 422)
        self.assertEqual(self.client.get('/auth/me', headers=self.customer).json()['meters'], ['MT_002'])

    def test_lock_terminates_all_sessions_and_unlock_requires_new_login(self):
        old = [self.customer, self.headers('test.customer')]
        self.assertEqual(self.save(active=False, meters=['MT_002']).status_code, 204)
        self.assertIsNone(self.accounts.login('test.customer', self.password))
        self.assertEqual(self.save().status_code, 409)
        self.assertEqual(self.save(expected_active=False, meters=['MT_002']).status_code, 204)
        for header in old:
            self.assertEqual(self.client.get('/auth/me', headers=header).status_code, 401)
        fresh = self.headers('test.customer')
        self.assertEqual(self.client.get('/auth/me', headers=fresh).json()['meters'], ['MT_002'])
