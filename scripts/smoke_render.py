"""Verify the public guest journey with only Python's standard library."""
import json
import sys
import time
import urllib.request
from decimal import Decimal

base = sys.argv[1].rstrip('/')
headers = {}


def request(path, method='GET'):
    req = urllib.request.Request(base + path, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as response:
        if response.status == 204:
            return
        if path == '/ui/':
            return response.read().decode()
        return json.load(response)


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
headers['Authorization'] = 'Bearer ' + request('/auth/guest', 'POST')['access_token']
try:
    if len(request('/meters')['items']) != 20:
        raise RuntimeError('Incomplete meter list')
    alerts = request('/meters/MT_003/alerts?start=2014-06-01&end=2014-06-02')
    if sum(r['reason'] == 'zero' for r in alerts['items']) != 8:
        raise RuntimeError('Unexpected zero readings')
    week = request('/meters/MT_002/weekly-comparison?week=2014-06-09')
    if round(Decimal(week['percent']), 2) != Decimal('7.76'):
        raise RuntimeError('Weekly comparison mismatch')
finally:
    request('/auth/logout', 'POST')
print('PASS: UI, guest session, 20 meters, 8 zero readings, +7.76%, logout')
