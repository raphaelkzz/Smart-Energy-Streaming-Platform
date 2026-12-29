"""Score replay windows with the exact week 10 predictor and persist personal reviews."""
import json
import secrets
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


REVIEW_JOIN = """ FROM alert_reviews LEFT JOIN alert_feedback
    USING (username,run_id,model_id,meter_id,stamp) """
REVIEW_KEY = 'username=? AND run_id=? AND model_id=? AND meter_id=? AND stamp=?'


def review_fields(row):
    values = dict(row) if row else {}
    return dict(acknowledged_at=values.get('acknowledged_at'), version=values.get('version', 0),
                status=values.get('status'), message=values.get('message') or '',
                received_at=values.get('received_at'))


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
              'SELECT meter_id,stamp,acknowledged_at,version,status,message,received_at' +
              REVIEW_JOIN + 'WHERE username=? AND run_id=? AND model_id=?',
            (user['username'], run_id, frozen()[3]))}
    allowed = set(accounts.allowed(user)).intersection(meters)
    items = [a for a in items if a['meter_id'] in allowed]
    for a in items:
        review = reviews.get((a['meter_id'], a['window_start_ms']))
        a.update(review_fields(review))
    items.sort(key=lambda a: (-a['window_start_ms'], a['meter_id']))
    return dict(meters=sorted(allowed), items=items)


def list_alerts(accounts, data, scope, start, end):
    with accounts.connect() as db:
        reviews = {r['stamp']: dict(r) for r in db.execute(
            'SELECT stamp,acknowledged_at,note,version,status,message,received_at' + REVIEW_JOIN +
            'WHERE username=? AND run_id=? AND model_id=? AND meter_id=? AND stamp>=? AND stamp<?',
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
                items.append(dict(**alert, **review_fields(review), note=review.get('note', '')))
        if page['next_after_ms'] is None:
            return items
        cursor = page['next_after_ms']


def acknowledge(accounts, user, scope, point, body):
    now = datetime.now(timezone.utc).isoformat()
    with accounts.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        if user['role'] != 'admin' and not db.execute(
            'SELECT 1 FROM grants WHERE username=? AND meter_id=?', (scope[0], scope[-1])).fetchone():
            raise HTTPException(404, 'Không tìm thấy công tơ')
        key = (*scope, point['window_start_ms'])
        row = db.execute('SELECT acknowledged_at,note,version,status,message,received_at' +
                         REVIEW_JOIN + 'WHERE ' + REVIEW_KEY, key).fetchone()
        current = review_fields(row)
        old_note = row['note'] if row else ''
        note = old_note if body.note is None else body.note.strip()
        status = body.status or current['status']
        message = current['message'] if body.message is None else body.message.strip()
        if status != 'abnormal':
            message = ''
        changed = (status, message) != (current['status'], current['message'])
        if row and not changed and note == old_note:
            return dict(**current, note=note)
        if body.version != current['version']:
            raise HTTPException(409, 'Phản hồi đã thay đổi. Hãy tải lại cảnh báo.')
        if row:
            db.execute('UPDATE alert_reviews SET note=?,version=version+1 WHERE ' + REVIEW_KEY, (note, *key))
        else:
            db.execute('INSERT INTO alert_reviews VALUES(?,?,?,?,?,?,?,?)', (*key, now, note, 1))
        if changed:
            # There is only one current decision per customer and alert. Withdrawing
            # or replacing a report invalidates its ID, including stale admin actions.
            report = status == 'abnormal'
            db.execute('DELETE FROM alert_feedback WHERE ' + REVIEW_KEY, key)
            db.execute('''INSERT INTO alert_feedback
                (username,run_id,model_id,meter_id,stamp,status,report_id,reported_at,message,
                 power_kw,threshold_kw,reason) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                (*key, status, secrets.token_hex(16) if report else None, now,
                 message, str(point['power_kw']), str(point['threshold_kw']), point['reason']))
        return dict(acknowledged_at=current['acknowledged_at'] or now, version=body.version+1,
                    status=status, message=message, note=note,
                    received_at=None if changed else current['received_at'])


def customer_feedback(accounts, run_id):
    """Return the choices and assignments only. The UI already has the alert windows."""
    with accounts.connect() as db:
        grants = db.execute("""SELECT g.username,g.meter_id
            FROM grants g JOIN users u ON g.username=u.username
            WHERE u.role='customer' AND u.active=1 ORDER BY g.username,g.meter_id""").fetchall()
        # Keep prior responses after a grant is withdrawn, without attributing
        # them to the next customer. Never select personal notes or messages.
        responses = db.execute("""SELECT f.username,f.meter_id,f.stamp AS window_start_ms,
                   f.status,f.reported_at AS responded_at,f.received_at
            FROM alert_feedback f JOIN users u ON f.username=u.username
            WHERE u.role='customer' AND f.run_id=? AND f.model_id=?
            ORDER BY f.reported_at DESC NULLS LAST,f.stamp DESC,f.username,f.meter_id""",
            (run_id, frozen()[3])).fetchall()
        return dict(assignments=[dict(g) for g in grants],items=[dict(r) for r in responses])


def reports(accounts, run_id):
    with accounts.connect() as db:
        rows = db.execute("""SELECT report_id,username,meter_id,stamp,reported_at,message,
                     power_kw,threshold_kw,reason,received_at,received_by
                FROM alert_feedback WHERE run_id=? AND model_id=? AND status='abnormal'
                ORDER BY reported_at DESC, report_id""", (run_id, frozen()[3]))
        return dict(items=[dict(r, source_local_time=source_label(r['stamp'])) for r in rows])


def receive(accounts, run_id, report_id, username):
    with accounts.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        where = "report_id=? AND run_id=? AND model_id=? AND status='abnormal'"
        key = (report_id, run_id, frozen()[3])
        db.execute('UPDATE alert_feedback SET received_at=?,received_by=? WHERE received_at IS NULL AND ' +
                   where, (datetime.now(timezone.utc).isoformat(), username, *key))
        row = db.execute('SELECT received_at,received_by FROM alert_feedback WHERE ' + where, key).fetchone()
        if not row:
            raise HTTPException(404, 'Báo cáo đã thay đổi hoặc được rút lại.')
        return dict(row)
