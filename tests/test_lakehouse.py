import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from api.app import create_app
from api.auth import Accounts
from api.data import ClickHouse, DataUnavailable
from api import lake


class TestLake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        accounts=Accounts(Path(temp.name)/'users.db')
        cls.client=TestClient(create_app(accounts,object()))
        cls.addClassCleanup(cls.client.close)
        for role in ['admin','customer']:
            pwd=secrets.token_urlsafe(24)
            accounts.create(role,pwd,role=role,meters=['MT_002'])
            setattr(cls,role,{'Authorization':'Bearer '+accounts.login(role,pwd)})

    def test_roles(self):
        self.assertEqual(self.client.get('/admin/lakehouse').status_code,401)
        self.assertEqual(self.client.get('/admin/lakehouse',headers=self.customer).status_code,403)
        report=self.client.get('/admin/lakehouse',headers=self.admin).json()
        self.assertNotIn('monthly',report)
        self.assertEqual(report['quality']['eligible'],345600)
        self.assertEqual(report['reconciliation']['differences'],0)
        self.assertEqual(len(report['tables']),8)

    def test_scope(self):
        for m in ['MT_003','MT_450']:
            self.assertEqual(self.client.get('/meters/'+m+'/monthly',headers=self.customer).status_code,404)
        rows=self.client.get('/meters/MT_002/monthly',headers=self.customer).json()['items']
        self.assertEqual(len(rows),6)
        self.assertEqual(round(rows[-1]['kwh'],2),19384.07)
        self.assertEqual(rows[2]['valid_slots'],2880)

    def test_no_drift(self):
        ch=ClickHouse({})
        release=lake.report(object())
        release['storage']='clickhouse'
        with patch.object(lake,'report',return_value=release),patch.object(ch,'query',return_value=[]):
            with self.assertRaises(DataUnavailable):
                lake.months(ch,'MT_002')
