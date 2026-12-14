import copy
import json
import sys
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from plan_replay_week04 import encoded, make_schedule, normalize, reference


class ReplayWeek04Tests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROOT / "research/week04/replay_plan.json").read_text(encoding="utf-8"))
        self.plan["fixture_duplicate_count"] = 2
        self.events = []
        for slot in range(4):
            for meter in ("MT_002", "MT_003"):
                self.events.append(normalize({"meter_id": meter,
                    "source_local_time": str(datetime(2014, 1, 1) + timedelta(minutes=15 * slot)),
                    "power_kw": "4.123456789012345", "split": "train", "source_day_quality": "regular"}, self.plan))

    def run_case(self, name):
        return reference(make_schedule(self.events, self.plan, name), self.plan)

    def test_source_precision_and_simulated_interval_start(self):
        event = self.events[0]
        self.assertEqual("4.123456789012345", event["power_kw"])
        self.assertEqual(1577836800000, event["event_time_ms"])
        self.assertEqual(900000, event["interval_end_ms"] - event["event_time_ms"])
        self.assertEqual("2014-01-01 00:00:00", event["source_local_time"])
        self.assertEqual(Decimal("8.246913578024690"), Decimal(self.run_case("C0_ordered")["energy_kwh"]))

    def test_dst_retained_but_masked_without_fake_utc_conversion(self):
        events = [normalize({"meter_id": "MT_002", "source_local_time": label,
                  "power_kw": "4", "split": "train", "source_day_quality": "dst_transition_day"}, self.plan)
                  for label in ("2014-03-30 00:45:00", "2014-03-30 01:00:00", "2014-03-30 01:15:00")]
        self.assertTrue(all(not event["consumption_evaluation_eligible"] for event in events))
        self.assertEqual([900000, 900000], [events[i+1]["event_time_ms"] - events[i]["event_time_ms"] for i in range(2)])

    def test_duplicate_does_not_change_energy(self):
        clean, duplicate = self.run_case("C0_ordered"), self.run_case("C1_duplicate")
        self.assertEqual(clean["windows"], duplicate["windows"])
        self.assertEqual(2, duplicate["counts"]["duplicate"])

    def test_conflict_keeps_first_valid_value(self):
        clean, conflict = self.run_case("C0_ordered"), self.run_case("C1_conflict")
        self.assertEqual(clean["windows"], conflict["windows"])
        self.assertEqual(1, conflict["counts"]["conflict"])

    def test_delay_changes_delivery_only(self):
        schedule = make_schedule(self.events, self.plan, "C2_closed_window")
        target = [message for message in schedule if message["event"]["event_id"] == self.events[0]["event_id"]]
        self.assertEqual(1, len(target))
        self.assertEqual(self.events[0], target[0]["event"])
        self.assertGreater(target[0]["delivery_seq"], 0)

    def test_delayed_measurement_in_open_window_is_kept(self):
        self.assertEqual(self.run_case("C0_ordered")["windows"], self.run_case("C2_open_window")["windows"])
        self.assertEqual(0, self.run_case("C2_open_window")["counts"]["late"])

    def test_closed_window_rejects_late_without_rewriting_result(self):
        result = self.run_case("C2_closed_window")
        self.assertEqual((7, 1, 0), (result["closed_windows"], result["counts"]["late"], result["open_windows"]))
        self.assertEqual(Decimal("7.21604938077160375"), Decimal(result["energy_kwh"]))

    def test_eof_does_not_close_last_two_intervals(self):
        result = self.run_case("C3_no_tail")
        self.assertEqual((4, 4), (result["closed_windows"], result["open_windows"]))

    def test_tail_closes_last_window_without_adding_energy(self):
        result = self.run_case("C0_ordered")
        self.assertEqual((8, 0, 4), (result["closed_windows"], result["open_windows"], result["counts"]["tail"]))
        self.assertEqual(self.events[-1]["interval_end_ms"], result["windows"][-1]["window_end_ms"])

    def test_invalid_copy_before_good_copy_does_not_win(self):
        result = self.run_case("C4_invalid")
        self.assertEqual(4, result["counts"]["invalid"])
        self.assertEqual(self.run_case("C0_ordered")["windows"], result["windows"])

    def test_boundary_equal_watermark_is_closed(self):
        plan = dict(self.plan, watermark_lag_ms=0)
        event = self.events[0]
        tail = dict(event, record_kind="tail", event_id="tail-boundary",
                    event_time_ms=event["interval_end_ms"], interval_end_ms=event["interval_end_ms"] + 900000)
        schedule = [{"delivery_seq": i, "partition": 0, "event": item} for i, item in enumerate([event, tail])]
        self.assertEqual(1, reference(schedule, plan)["closed_windows"])

    def test_seeded_schedule_and_ids_repeat(self):
        first = make_schedule(self.events, self.plan, "C1_duplicate")
        second = make_schedule(self.events, self.plan, "C1_duplicate")
        self.assertEqual(encoded(first), encoded(second))
        other_run = copy.deepcopy(first)
        for message in other_run:
            message["run_id"] = "different-run"
        self.assertEqual(reference(first, self.plan), reference(other_run, self.plan))

    def test_reject_invalid_source_values_and_unaligned_labels(self):
        row = {"meter_id": "MT_002", "source_local_time": "2014-01-01 00:00:00",
               "power_kw": "4", "split": "train", "source_day_quality": "regular"}
        for value in ("NaN", "Infinity", "-1"):
            with self.assertRaises(ValueError):
                normalize(dict(row, power_kw=value), self.plan)
        for label in ("2014-01-01 00:01:00", "2014-07-01 00:00:00"):
            with self.assertRaises(ValueError):
                normalize(dict(row, source_local_time=label), self.plan)

    def test_oracle_refuses_multi_partition_or_disordered_envelopes(self):
        schedule = make_schedule(self.events, self.plan, "C0_ordered")
        schedule[0]["partition"] = 1
        with self.assertRaises(ValueError):
            reference(schedule, self.plan)
        schedule[0]["partition"] = 0
        schedule[0]["delivery_seq"] = 1
        with self.assertRaises(ValueError):
            reference(schedule, self.plan)


if __name__ == "__main__":
    unittest.main()
