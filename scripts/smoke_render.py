"""End-to-end check for the password-protected Render web service and its Docker image."""
import getpass
import json
import os
import sys
import time
import urllib.error
import urllib.request
from decimal import Decimal
from urllib.parse import urlsplit


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check(base, passwords):
    base = base.rstrip('/')
    url = urlsplit(base)
    if url.scheme != 'https' and not (url.scheme == 'http' and url.hostname in ('localhost', '127.0.0.1')):
        raise ValueError('Use HTTPS for remote servers')
    opener = urllib.request.build_opener(NoRedirect)

    def request(path, token=None, method='GET', payload=None, expected=200):
        headers = {'Authorization': 'Bearer ' + token} if token else {}
        if payload is not None:
            headers['Content-Type'] = 'application/json'
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(base + path, data=data, method=method, headers=headers)
        try:
            with opener.open(req, timeout=60) as response:
                if response.status != expected:
                    raise RuntimeError(f'{path} returned {response.status} instead of {expected}')
                if expected == 204:
                    return
                if path == '/ui/':
                    return response.read().decode()
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code != expected:
                raise

    for attempt in range(30):
        try:
            if request('/health')['status'] == 'ok':
                break
        except OSError:
            if attempt == 29:
                raise
        time.sleep(2)
    else:
        raise RuntimeError('API not ready')

    if '/ui/assets/' not in request('/ui/'):
        raise RuntimeError('Missing UI bundle')
    request('/admin/users', expected=401)
    request('/admin/lakehouse', expected=401)
    request('/alerts', expected=401)
    request('/auth/guest', method='POST', expected=404)
    for name, role in [('admin_dien', 'admin'), ('demo_dien', 'customer')]:
        token = request('/auth/login', method='POST', payload={
            'username': name, 'password': passwords[name]})['access_token']
        try:
            identity = request('/auth/me', token)
            if identity['role'] != role or identity['username'] != name:
                raise RuntimeError('Unexpected account')
            feed = request('/alerts', token)
            if feed['meters'] != identity['meters'] or any(
                    row['meter_id'] not in identity['meters'] for row in feed['items']):
                raise RuntimeError('Alert scope mismatch')
            if role == 'admin' and len(feed['items']) != 365:
                raise RuntimeError('Incomplete admin inbox')
            print('PASS inbox', role, len(feed['items']), 'intervals')
            if role == 'admin':
                release=request('/admin/lakehouse', token)
                if (release['lineage']['matched']!=120 or release['operations']['status']!='success'
                        or not all(release['quality_gate']['checks'].values())):
                    raise RuntimeError('Invalid pipeline evidence')
                if release['reconciliation']!=dict(flink_rows=347520,differences=0,monthly=120):
                    raise RuntimeError('Unverified lakehouse release')
                months=request('/meters/MT_002/monthly', token)['items']
                if len(months)!=6 or round(months[-1]['kwh'],2)!=19384.07:
                    raise RuntimeError('Unexpected Gold total')
                if len(request('/meters', token)['items']) != 20:
                    raise RuntimeError('Incomplete meter list')
                customer = next(u for u in request('/admin/users', token)['items']
                                if u['username'] == 'demo_dien')
                allowed = customer['meters']
                alerts = request('/meters/MT_003/alerts?start=2014-06-01&end=2014-06-02', token)
                if sum(r['reason'] == 'zero' for r in alerts['items']) != 8:
                    raise RuntimeError('Unexpected zero readings')
                week = request('/meters/MT_002/weekly-comparison?week=2014-06-09', token)
                if round(Decimal(week['percent']), 2) != Decimal('7.76'):
                    raise RuntimeError('Weekly comparison mismatch')
            else:
                request('/admin/users', token, expected=403)
                request('/admin/lakehouse', token, expected=403)
                if identity['meters'] != allowed:
                    raise RuntimeError('Customer grants mismatch')
                outside = next((m for m in ('MT_%03d' % n for n in range(2, 22)) if m not in allowed), None)
                if outside:
                    request('/meters/' + outside, token, expected=404)
                    request('/meters/' + outside + '/monthly', token, expected=404)
            print('PASS', role, len(identity['meters']), 'meters')
        finally:
            request('/auth/logout', token, 'POST', expected=204)
        request('/auth/me', token, expected=401)
    print('PASS: UI, login, permissions, 8 zero readings, +7.76%, logout')


if __name__ == '__main__':
    # CI credentials are random, scoped to the local test container, and never sent to a remote host.
    base = sys.argv[1]
    local = urlsplit(base).hostname in ('localhost', '127.0.0.1')
    credentials = {name: (os.getenv('TEST_' + name.upper()) if local else None)
                   or getpass.getpass(name + ': ') for name in ('admin_dien', 'demo_dien')}
    check(base, credentials)
