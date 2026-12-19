"""Read-only ClickHouse adapter; bind values, never accept client SQL/run IDs."""
import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from decimal import Decimal, localcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'artifacts/api/settings.json'
PLAN = json.loads((ROOT / 'research/week04/replay_plan.json').read_text(encoding='utf-8'))
SOURCE_START = datetime.fromisoformat(PLAN['source_start'])
SOURCE_END = datetime.fromisoformat(PLAN['source_end_exclusive'])
ANCHOR_MS = int(datetime.fromisoformat(PLAN['simulation_start']).timestamp() * 1000)
RUN_ID = 'fl-full-v1'


def to_ms(source):
    return ANCHOR_MS + int((source - SOURCE_START).total_seconds() * 1000)


def source_label(stamp):
    return (SOURCE_START + timedelta(milliseconds=int(stamp) - ANCHOR_MS)).isoformat(sep=' ')


DST_START = to_ms(datetime(2014, 3, 30))
DST_END = to_ms(datetime(2014, 3, 31))


def metadata(run_id=RUN_ID):
    return dict(run_id=run_id, dataset_sha256=PLAN['source_sha256'],
                source='UCI historical replay', time_basis=PLAN['time_basis'],
                source_start=PLAN['source_start'], source_end_exclusive=PLAN['source_end_exclusive'],
                source_time_note='Original local label; not a verified historical UTC timestamp',
                interval_minutes=15, dst_excluded_date='2014-03-30')


class DataUnavailable(Exception):
    pass


def coverage_days(meter, run_id, start, end, received, watermark):
    days = {}
    current = start
    while current < end:
        day = current.date().isoformat()
        if day not in days:
            status = 'measured'
            if run_id not in (RUN_ID, 'uci-snapshot-v1') and (day != '2014-06-01' or meter not in ('MT_002', 'MT_003')):
                status = 'outside_replay'
            elif DST_START <= to_ms(current) < DST_END:
                status = 'dst'
            days[day] = dict(day=day, status=status, expected=0, received=0, missing=[], pending=[])
        item = days[day]
        stamp = to_ms(current)
        if item['status'] == 'measured':
            item['expected'] += 1
            if stamp in received:
                item['received'] += 1
            else:
                key = 'missing' if stamp + 900000 <= watermark else 'pending'
                item[key].append(current.strftime('%H:%M'))
        current += timedelta(minutes=15)
    return list(days.values())


def compare_weeks(start, slots):
    """Compare two complete Monday–Sunday weeks on the source's 15-minute grid."""
    weeks = []
    totals = []
    with localcontext() as context:
        context.prec = 50
        for monday in (start - timedelta(days=7), start):
            first = to_ms(monday)
            bands = [Decimal(0)] * 6
            received = 0
            for index in range(7 * 96):
                stamp = first + index * 900000
                if stamp in slots:
                    received += 1
                    bands[(index % 96) // 16] += Decimal(slots[stamp])
            weeks.append(dict(start=monday.date().isoformat(), received=received))
            totals.append(bands)

        if any(week['received'] != 672 for week in weeks):
            return dict(status='incomplete', weeks=weeks)

        previous, current = totals
        for week, bands in zip(weeks, totals):
            week['kwh'] = str(sum(bands))
        delta = sum(current) - sum(previous)
        percent = delta * 100 / sum(previous) if sum(previous) else None
        changes = [new - old for old, new in zip(previous, current)]
        largest = max(changes) if delta > 0 else min(changes)
        intervals = [
            dict(hour=i * 4, previous=str(previous[i]), current=str(current[i]),
                 delta=str(change), highlight=delta != 0 and change == largest)
            for i, change in enumerate(changes)
        ]
        return dict(status='complete', weeks=weeks, intervals=intervals,
                    delta=str(delta), percent=str(percent) if percent is not None else None)


class ClickHouse:
    def __init__(self, config, demo_run=None):
        self.config = config
        if demo_run is not None and not demo_run.startswith('w13-demo-'):
            raise ValueError('Expected a week 13 demo run')
        self.run_id = demo_run or RUN_ID
        self.view = 'smart_energy.api_week13_demo_windows' if demo_run else 'smart_energy.api_week11_windows'

    def query(self, sql, params):
        cfg = self.config
        args = {'param_' + k: str(v) for k, v in params.items()}
        # These limits are also fixed in the reader's ClickHouse settings.
        args.update(wait_end_of_query='1')
        auth = base64.b64encode(f"{cfg['user']}:{cfg['password']}".encode()).decode()
        req = urllib.request.Request(cfg['url'] + '/?' + urllib.parse.urlencode(args),
            data=(sql + ' FORMAT JSON').encode(), headers={'Authorization': 'Basic ' + auth})
        try:
            with urllib.request.urlopen(req, timeout=12) as response:
                return json.load(response)['data']
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, OSError) as exc:
            raise DataUnavailable('Data service unavailable') from exc

    def where(self, meters, start, end, include_dst):
        params = dict(start=to_ms(start), end=to_ms(end))
        names = []
        for i, meter in enumerate(meters):
            key = 'meter' + str(i)
            params[key] = meter
            names.append('{' + key + ':String}')
        condition = ('meter_id IN (' + ','.join(names) + ') AND '
                     'window_start_ms >= {start:Int64} AND window_start_ms < {end:Int64}')
        if self.run_id != RUN_ID:
            condition += ' AND run_id = {run:String}'
            params['run'] = self.run_id
        if not include_dst:
            condition += ' AND NOT (window_start_ms >= {dst_start:Int64} AND window_start_ms < {dst_end:Int64})'
            params.update(dst_start=DST_START, dst_end=DST_END)
        return condition, params

    def alert_candidates(self, bounds):
        # The UCI replay starts at midnight. Keep the read-only 1001-row cap
        # by returning one compact array per meter, not all 347,520 readings.
        condition, params = self.where(list(bounds), SOURCE_START, SOURCE_END, False)
        params.update(anchor=ANCHOR_MS, limits=[v for hours in bounds.values() for v in hours],
                      ids=list(bounds))
        rows = self.query('''
            SELECT meter_id, groupArray((window_start_ms, power_kw)) AS candidates
            FROM ''' + self.view + ''' WHERE ''' + condition + '''
            AND (toFloat64(power_kw) = 0 OR toFloat64(power_kw) >=
                arrayElement({limits:Array(Int64)},
                    (indexOf({ids:Array(String)}, meter_id) - 1) * 24
                    + intDiv(window_start_ms - {anchor:Int64}, 3600000) % 24 + 1))
            GROUP BY meter_id''', params)
        for row in rows:
            for stamp, power in row['candidates']:
                yield row['meter_id'], int(stamp), power

    def readings(self, meter, start, end, after_ms, limit):
        condition, params = self.where([meter], start, end, True)
        params.update(after=after_ms, limit=limit + 1)
        rows = self.query('''SELECT meter_id,window_start_ms,window_end_ms,power_kw,energy_kwh,
            reading_count FROM ''' + self.view + ' WHERE ' + condition + '''
            AND window_start_ms > {after:Int64} ORDER BY window_start_ms LIMIT {limit:UInt32}''', params)
        has_more = len(rows) > limit
        rows = rows[:limit]
        for row in rows:
            stamp = int(row['window_start_ms'])
            row['window_start_ms'] = stamp
            row['window_end_ms'] = int(row['window_end_ms'])
            row['reading_count'] = int(row['reading_count'])
            row['source_local_time'] = source_label(stamp)
            row['consumption_evaluation_eligible'] = not DST_START <= stamp < DST_END
        return dict(items=rows, next_after_ms=rows[-1]['window_start_ms'] if has_more else None)

    def coverage(self, meter, start, end):
        # One snapshot for both the run's event-time frontier and distinct visible slots.
        rows = self.query('''SELECT maxIf(watermark_ms, kind='audit') AS frontier,
            groupUniqArrayIf(window_start_ms, kind='window') AS slots
            FROM smart_energy.api_coverage WHERE run_id={run:String} AND
            (kind='audit' OR (meter_id={meter:String} AND kind='window'
              AND window_start_ms>={start:Int64} AND window_start_ms<{end:Int64}))''',
            dict(run=self.run_id, meter=meter, start=to_ms(start), end=to_ms(end)))
        snapshot = rows[0]
        return coverage_days(meter, self.run_id, start, end,
                             set(map(int, snapshot['slots'])), int(snapshot['frontier']))

    def weekly_comparison(self, meter, start):
        previous = start - timedelta(days=7)
        end = start + timedelta(days=7)
        if self.run_id != RUN_ID:
            return dict(status='outside_replay')
        if to_ms(previous) < DST_END and to_ms(end) > DST_START:
            return dict(status='dst')
        condition, params = self.where([meter], previous, end, False)
        # Read both weeks in one snapshot, within the reader's 1,001-row limit.
        result = self.query('SELECT groupArray((window_start_ms, energy_kwh)) AS slots FROM '
                            + self.view + ' WHERE ' + condition, params)
        slots = {int(stamp): energy for stamp, energy in result[0]['slots']}
        return compare_weeks(start, slots)

    def summary(self, meters, start, end, include_dst):
        if not meters:
            return []
        condition, params = self.where(meters, start, end, include_dst)
        rows = self.query('''SELECT meter_id, count() AS windows,
            toString(sum(toDecimal256(energy_kwh,24))) AS energy_kwh,
            toString(max(toDecimal256(power_kw,24))) AS peak_power_kw
            FROM ''' + self.view + ' WHERE ' + condition + ' GROUP BY meter_id ORDER BY meter_id', params)
        for row in rows:
            row['windows'] = int(row['windows'])
        return rows
