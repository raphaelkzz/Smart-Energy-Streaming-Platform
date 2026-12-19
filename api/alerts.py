"""Score replay windows with the exact week 10 predictor and persist personal reviews."""
import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from fastapi import HTTPException

from .data import ROOT, source_label, to_ms

# Week 10 is a frozen standalone script with sibling imports and a locked file hash.
sys.path.insert(0, str(ROOT / 'scripts'))
import median_mad_week10 as scorer


@lru_cache(maxsize=1)
def frozen():
    folder = ROOT / 'research/week10/run-20261107'
    lock_path = folder / 'lock.json'
    attestation = json.loads((folder / 'verification.json').read_text())
    model_id = scorer.digest(lock_path)
    lock = json.loads(lock_path.read_text())
    if model_id != attestation['lock_sha256'] or scorer.digest(Path(scorer.__file__)) != lock['script_sha256']:
        raise RuntimeError('Week 10 lock or predictor changed')
    for name in ('model.json', 'protocol.json'):
        if scorer.digest(folder / name) != lock['hashes'][name]:
            raise RuntimeError('Week 10 model or protocol changed')
    return (json.loads((folder / 'model.json').read_text()), json.loads((folder / 'protocol.json').read_text()),
            lock['selected_k'], model_id)


def detect(row):
    model, protocol, k, _ = frozen()
    point = dict(row, source_day_quality='regular' if row['consumption_evaluation_eligible'] else 'dst')
    alarm, threshold, _ = scorer.predict(model, protocol, k, point)
    if alarm:
        return dict(window_start_ms=row['window_start_ms'], source_local_time=row['source_local_time'],
                    power_kw=row['power_kw'], threshold_kw=threshold,
                    reason='zero' if Decimal(row['power_kw']) == 0 else 'high')


@lru_cache(maxsize=32)
def hourly_bounds(meter):
    # Round down for the storage prefilter. Only detect() decides whether to alert.
    bounds = []
    for hour in range(24):
        sample = detect(dict(meter_id=meter, window_start_ms=0, power_kw='0',
                             consumption_evaluation_eligible=True,
                             source_local_time=f'2014-01-01 {hour:02}:00:00'))
        bounds.append(int(Decimal(sample['threshold_kw'])) if sample else 0)
    return bounds


def inbox(accounts, data, user, run_id):
    meters = accounts.allowed(user)
    if not meters:
        return dict(meters=[], items=[])
    bounds = {meter: hourly_bounds(meter) for meter in meters}
    items = []
    for meter, stamp, power in data.alert_candidates(bounds):
        alert = detect(dict(meter_id=meter, window_start_ms=stamp, power_kw=power,
                            source_local_time=source_label(stamp), consumption_evaluation_eligible=True))
        if alert:
            items.append(dict(meter_id=meter, **alert))
    # Reviews are personal even when an admin and a customer watch the same meter.
    with accounts.connect() as db:
        reviews = {(r['meter_id'], r['stamp']): r for r in db.execute(
            '''SELECT meter_id,stamp,acknowledged_at,version FROM alert_reviews
               WHERE username=? AND run_id=? AND model_id=?''',
            (user['username'], run_id, frozen()[3]))}
    allowed = set(accounts.allowed(user)).intersection(meters)
    items = [a for a in items if a['meter_id'] in allowed]
    for a in items:
        review = reviews.get((a['meter_id'], a['window_start_ms']))
        a['acknowledged_at'] = review['acknowledged_at'] if review else None
        a['version'] = review['version'] if review else 0
    items.sort(key=lambda a: (-a['window_start_ms'], a['meter_id']))
    return dict(meters=sorted(allowed), items=items)


def list_alerts(accounts, data, scope, start, end):
    with accounts.connect() as db:
        reviews = {r['stamp']: dict(r) for r in db.execute(
            '''SELECT stamp,acknowledged_at,note,version FROM alert_reviews
               WHERE username=? AND run_id=? AND model_id=? AND meter_id=? AND stamp>=? AND stamp<?''',
            (*scope, to_ms(start), to_ms(end)))}
    meter = scope[-1]
    items = []
    cursor = -1
    while True:
        page = data.readings(meter, start, end, cursor, 1000)
        for row in page['items']:
            alert = detect(row)
            if alert:
                review = reviews.get(row['window_start_ms'], {})
                items.append(dict(**alert, acknowledged_at=review.get('acknowledged_at'),
                                  note=review.get('note', ''), version=review.get('version', 0)))
        if page['next_after_ms'] is None:
            return items
        cursor = page['next_after_ms']


def acknowledge(accounts, user, scope, stamp, note, version):
    now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    with accounts.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        if user['role'] != 'admin' and not db.execute(
            'SELECT 1 FROM grants WHERE username=? AND meter_id=?', (scope[0], scope[-1])).fetchone():
            raise HTTPException(404, 'Không tìm thấy công tơ')
        key = (*scope, stamp)
        where = 'username=? AND run_id=? AND model_id=? AND meter_id=? AND stamp=?'
        row = db.execute('SELECT acknowledged_at,note,version FROM alert_reviews WHERE ' + where, key).fetchone()
        if row and row['note'] == note:
            return dict(row)
        if version != (row['version'] if row else 0):
            raise HTTPException(409, 'Ghi chú đã thay đổi. Hãy tải lại cảnh báo.')
        if row:
            now = row['acknowledged_at']
            db.execute('UPDATE alert_reviews SET note=?,version=version+1 WHERE ' + where, (note, *key))
        else:
            db.execute('INSERT INTO alert_reviews VALUES(?,?,?,?,?,?,?,?)', (*key, now, note, 1))
        return dict(acknowledged_at=now, note=note, version=version+1)
