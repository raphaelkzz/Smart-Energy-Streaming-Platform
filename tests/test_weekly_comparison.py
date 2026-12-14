import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock

from fastapi.testclient import TestClient

from api.app import create_app
from api.data import ClickHouse, compare_weeks, to_ms


class WeeklyComparisonTests(unittest.TestCase):
    start = datetime(2014, 6, 9)
    first = to_ms(start - timedelta(days=7))

    def readings(self, value='1'):
        return {self.first + index * 900000: value for index in range(1344)}

    def test_decrease_and_precise_band_totals(self):
        slots = self.readings()
        slots[to_ms(self.start) + 16 * 3600000] = '0.1234'
        slots[to_ms(self.start)] = '1.001'
        result = compare_weeks(self.start, slots)
        self.assertEqual(Decimal(result['delta']), Decimal('-0.8756'))
        self.assertEqual(sum(Decimal(row['delta']) for row in result['intervals']), Decimal('-0.8756'))
        self.assertEqual([row['hour'] for row in result['intervals'] if row['highlight']], [16])

    def test_zero_baseline_and_tied_increases(self):
        slots = self.readings('0')
        slots[to_ms(self.start)] = '3'
        slots[to_ms(self.start) + 4 * 3600000] = '3'
        result = compare_weeks(self.start, slots)
        self.assertIsNone(result['percent'])
        self.assertEqual(result['delta'], '6')
        self.assertEqual([row['hour'] for row in result['intervals'] if row['highlight']], [0, 4])

    def test_equal_totals_with_different_profiles(self):
        slots = self.readings()
        slots[to_ms(self.start)] = '2'
        slots[to_ms(self.start) + 4 * 3600000] = '0'
        result = compare_weeks(self.start, slots)
        self.assertEqual(Decimal(result['percent']), 0)
        self.assertFalse(any(band['highlight'] for band in result['intervals']))

    def test_missing_slot_cannot_be_replaced_by_duplicate(self):
        slots = list(self.readings().items())
        slots[0] = slots[1]
        data = ClickHouse({})
        data.query = Mock(return_value=[{'slots': slots}])
        result = data.weekly_comparison('MT_002', self.start)
        self.assertEqual(result['status'], 'incomplete')
        self.assertEqual([week['received'] for week in result['weeks']], [671, 672])
        self.assertNotIn('delta', result)

    def test_exclude_dst_in_either_week_and_one_day_demo(self):
        for day in (24, 31):
            result = ClickHouse({}).weekly_comparison('MT_002', datetime(2014, 3, day))
            self.assertEqual(result['status'], 'dst')
        demo = ClickHouse({}, 'w13-demo-test')
        self.assertEqual(demo.weekly_comparison('MT_002', self.start)['status'], 'outside_replay')

    def test_access_and_week_boundaries(self):
        accounts = Mock()
        accounts.allowed.return_value = ['MT_002']
        data = Mock(run_id='fl-full-v1')
        data.weekly_comparison.return_value = {'status': 'incomplete'}
        with TestClient(create_app(accounts, data)) as client:
            url = '/meters/MT_002/weekly-comparison'
            self.assertEqual(client.get(url + '?week=2014-06-09').status_code, 401)
            client.headers.update({'Authorization': 'Bearer test'})
            self.assertEqual(client.get('/meters/MT_003/weekly-comparison?week=2014-06-09').status_code, 404)
            for week in ['2014-01-06', '2014-06-10', '2014-06-30']:
                self.assertEqual(client.get(url, params={'week': week}).status_code, 422)
            data.weekly_comparison.assert_not_called()
            for week in ['2014-01-13', '2014-06-23']:
                self.assertEqual(client.get(url, params={'week': week}).status_code, 200)
