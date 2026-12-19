"""Read-only UCI snapshot for the public demo. No access to the operator's databases."""
import csv
import hashlib
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from decimal import Decimal, localcontext

from .auth import METERS
from .data import (ROOT, PLAN, SOURCE_START, SOURCE_END, DST_START, DST_END,
                   compare_weeks, coverage_days, source_label, to_ms)

SNAPSHOT = ROOT / 'uci.sqlite3'
STEP = 900_000


def build(path=SNAPSHOT):
    source = ROOT / PLAN['source_subset']
    if hashlib.sha256(source.read_bytes()).hexdigest() != PLAN['source_sha256']:
        raise ValueError('UCI file checksum mismatch')
    if path.exists():
        raise FileExistsError(path)

    def rows():
        with source.open(encoding='utf-8', newline='') as stream:
            for row in csv.DictReader(stream):
                stamp = to_ms(datetime.fromisoformat(row['source_local_time']))
                power = Decimal(row['power_kw'])
                meter = row['meter_id']
                if (meter not in METERS or not power.is_finite() or power < 0
                        or not to_ms(SOURCE_START) <= stamp < to_ms(SOURCE_END) or stamp % STEP):
                    raise ValueError('Invalid UCI slot')
                yield meter, stamp, str(power), str(power / 4)

    with closing(sqlite3.connect(path)) as db, db:
        db.execute('''CREATE TABLE readings(meter_id TEXT, stamp INTEGER, power_kw TEXT,
                    energy_kwh TEXT, PRIMARY KEY(meter_id,stamp)) WITHOUT ROWID''')
        db.executemany('INSERT INTO readings VALUES (?,?,?,?)', rows())
        if db.execute('SELECT count(*) FROM readings').fetchone()[0] != 347520:
            raise ValueError('Incomplete snapshot')


class Snapshot:
    run_id = 'uci-snapshot-v1'
    source = 'UCI offline snapshot (CSV)'

    def __init__(self, path=SNAPSHOT):
        self.uri = path.resolve().as_uri() + '?mode=ro&immutable=1'

    def slots(self, meter, start, end, after=-1, limit=-1):
        with closing(sqlite3.connect(self.uri, uri=True)) as db:
            return db.execute('''SELECT stamp,power_kw,energy_kwh FROM readings
                WHERE meter_id=? AND stamp>=? AND stamp<? ORDER BY stamp LIMIT ?''',
                (meter, max(to_ms(start), after + 1), to_ms(end), limit)).fetchall() if after < to_ms(end) else []

    def alert_candidates(self, bounds):
        with closing(sqlite3.connect(self.uri, uri=True)) as db:
            for meter, hours in bounds.items():
                for stamp, power in db.execute(
                        'SELECT stamp,power_kw FROM readings WHERE meter_id=? AND (stamp<? OR stamp>=?)',
                        (meter, DST_START, DST_END)):
                    hour = (stamp - to_ms(SOURCE_START)) // 3600000 % 24
                    if float(power) == 0 or float(power) >= hours[hour]:
                        yield meter, stamp, power

    def readings(self, meter, start, end, after_ms, limit):
        slots = self.slots(meter, start, end, after_ms, limit + 1)
        items = [dict(meter_id=meter, window_start_ms=t, window_end_ms=t+STEP,
                      source_local_time=source_label(t), power_kw=p, energy_kwh=e,
                      reading_count=1, consumption_evaluation_eligible=not DST_START <= t < DST_END)
                 for t, p, e in slots[:limit]]
        return dict(items=items, next_after_ms=slots[limit-1][0] if len(slots) > limit else None)

    def summary(self, meters, start, end, include_dst):
        results = []
        with localcontext() as ctx:
            ctx.prec = 50
            for meter in sorted(meters):
                rows = [(Decimal(p), Decimal(e)) for t, p, e in self.slots(meter, start, end)
                        if include_dst or not DST_START <= t < DST_END]
                if rows:
                    results.append(dict(meter_id=meter, windows=len(rows),
                                        energy_kwh=str(sum(e for _, e in rows)),
                                        peak_power_kw=str(max(p for p, _ in rows))))
        return results

    def coverage(self, meter, start, end):
        received = {t for t, _, _ in self.slots(meter, start, end)}
        return coverage_days(meter, self.run_id, start, end, received, to_ms(SOURCE_END))

    def weekly_comparison(self, meter, start):
        previous, end = start - timedelta(days=7), start + timedelta(days=7)
        if to_ms(previous) < DST_END and to_ms(end) > DST_START:
            return dict(status='dst')
        return compare_weeks(start, {t: e for t, _, e in self.slots(meter, previous, end)})


if __name__ == '__main__':
    build()
