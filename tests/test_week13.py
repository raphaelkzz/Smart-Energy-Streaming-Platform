import secrets
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from api.alerts import detect
from api.app import create_app
from api.auth import Accounts
from api.data import to_ms


class Windows:
    def __init__(self):
        self.rows = []
        for minute, power in [(0, '0'), (15, '1'), (30, '999')]:
            day = datetime(2014, 6, 1, 1, minute)
            self.rows.append(dict(meter_id='MT_003', source_local_time=str(day), power_kw=power,
                                  window_start_ms=to_ms(day), consumption_evaluation_eligible=True))

    def readings(self, meter, start, end, after, limit):
        # Deliberately short pages to exercise cursor handling.
        rows = [r for r in self.rows if r['meter_id']==meter and
                to_ms(start)<=r['window_start_ms']<to_ms(end) and r['window_start_ms']>after]
        return dict(items=rows[:1], next_after_ms=rows[0]['window_start_ms'] if len(rows)>1 else None)


class AlertTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.accounts = Accounts(Path(tmp.name) / 'reviews.sqlite')
        self.data = Windows()
        self.client = TestClient(create_app(self.accounts, self.data))
        self.addCleanup(self.client.close)
        pwd = secrets.token_urlsafe()
        self.accounts.create('alice', pwd, meters=['MT_003'])
        self.headers = {'Authorization': 'Bearer '+self.accounts.login('alice', pwd)}
        self.url = '/meters/MT_003/alerts'
        self.params = dict(start='2014-06-01', end='2014-06-02')

    def put(self, index=0, note='', version=0):
        stamp = self.data.rows[index]['window_start_ms']
        return self.client.put(f'{self.url}/{stamp}/review', headers=self.headers,
                               json=dict(note=note, version=version))

    def test_frozen_scoring_pages_and_dst(self):
        result = self.client.get(self.url, headers=self.headers, params=self.params)
        self.assertEqual([r['reason'] for r in result.json()['items']], ['zero', 'high'])
        self.assertIsNone(detect(dict(self.data.rows[0], consumption_evaluation_eligible=False)))

    def test_retries_edits_conflicts_and_limits(self):
        first = self.put(note='đã xem').json()
        self.assertEqual(first['version'], 1)
        self.assertEqual(self.put(note='đã xem').json(), first)
        self.assertEqual(self.put(note='sửa', version=0).status_code, 409)
        edited = self.put(note='sửa', version=1).json()
        self.assertEqual(edited['version'], 2)
        self.assertEqual(edited['acknowledged_at'], first['acknowledged_at'])
        self.assertEqual(self.put(note='a'*501, version=2).status_code, 422)
        self.assertEqual(self.put(index=1).status_code, 404)

    def test_private_notes_and_revocation(self):
        self.assertEqual(self.put(note='riêng').status_code, 200)
        pwd = secrets.token_urlsafe()
        self.accounts.create('other', pwd, meters=['MT_003'])
        other = {'Authorization': 'Bearer '+self.accounts.login('other', pwd)}
        self.assertEqual(self.client.get(self.url, headers=other, params=self.params).json()['items'][0]['note'], '')
        self.accounts.grant('alice', 'MT_003', False)
        self.assertEqual(self.client.get(self.url, headers=self.headers, params=self.params).status_code, 404)
        self.assertEqual(self.put().status_code, 404)
        self.assertEqual(self.client.get(self.url, params=self.params).status_code, 401)

    def test_feedback_for_admin_only_is_scoped_private_and_current(self):
        path = '/admin/alert-feedback'
        pwd = secrets.token_urlsafe()
        self.accounts.create('operator', pwd, 'admin')
        self.accounts.create('bob', pwd, meters=['MT_003'])
        admin = {'Authorization': 'Bearer '+self.accounts.login('operator', pwd)}
        self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.client.get(path, headers=self.headers).status_code, 403)
        def read():
            return self.client.get(path, headers=admin).json()
        self.assertEqual(len(read()['assignments']), 2)
        self.put(note='personal')
        self.assertEqual(read()['items'], [])
        url = self.url+'/'+str(self.data.rows[0]['window_start_ms'])+'/review'
        for version, status in enumerate(('normal', 'unsure', 'abnormal', 'normal'), 1):
            payload = dict(version=version,status=status)
            if status == 'abnormal':
                payload['message'] = 'report'
            self.assertEqual(self.client.put(url,headers=self.headers,json=payload).status_code,200)
            item, = read()['items']
            self.assertEqual((item['username'], item['status']), ('alice',status))
            self.assertTrue(item['responded_at'])
            self.assertNotIn('note',item)
            self.assertNotIn('message',item)
            self.assertEqual(len(self.client.get('/admin/alert-reports',headers=admin).json()['items']),
                             int(status=='abnormal'))
        self.accounts.grant('alice','MT_003',False)
        self.assertEqual(read()['assignments'],[dict(username='bob',meter_id='MT_003')])
        self.assertEqual(read()['items'][0]['username'],'alice')

    def test_customer_report_lifecycle(self):
        password = secrets.token_urlsafe()
        self.accounts.create('owner', password, 'admin')
        admin = {'Authorization': 'Bearer '+self.accounts.login('owner', password)}
        url = f"{self.url}/{self.data.rows[0]['window_start_ms']}/review"
        path = '/admin/alert-reports'
        def reports():
            return self.client.get(path, headers=admin).json()['items']
        def send(**kwargs):
            return self.client.put(url, headers=self.headers, json=kwargs)
        self.assertEqual(self.client.get(path, headers=self.headers).status_code, 403)
        self.assertEqual(send(status='bad', version=0).status_code, 422)
        self.assertEqual(self.client.put(url, headers=admin, json=dict(version=0,status='abnormal')).status_code,403)
        self.assertEqual(self.put(note='private').status_code, 200)
        for i, status in enumerate(['normal','unsure'],1):
            r = send(status=status,version=i).json()
            self.assertEqual((r['status'],r['note']), (status,'private'))
            self.assertEqual(reports(), [])
        data = dict(status='abnormal', message='Please check', version=3)
        self.assertEqual(send(**data).json(),send(**data).json())
        report, = reports()
        self.assertEqual(report['message'],'Please check')
        self.assertEqual(report['username'],'alice')
        self.assertNotIn('private',str(report))
        action = path+'/'+report['report_id']+'/receive'
        self.assertEqual(self.client.put(action,headers=self.headers).status_code,403)
        receipt = self.client.put(action,headers=admin).json()
        self.assertEqual(receipt['received_by'],'owner')
        self.assertEqual(self.client.put(action,headers=admin).json(),receipt)
        self.assertEqual(send(version=4,note='new private note').json()['received_at'],receipt['received_at'])
        self.assertEqual(send(version=4,status='normal').status_code,409)
        self.assertEqual(send(version=5,status='abnormal',message='new').json()['received_at'],None)
        self.assertEqual(self.client.put(action,headers=admin).status_code,404)
        self.assertEqual(send(version=6,status='normal').json()['message'],'')
        self.assertEqual(reports(),[])
        self.accounts.grant('alice','MT_003',False)
        self.assertEqual(send(version=7,status='abnormal').status_code,404)
