import csv
import json
import sys
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from audit_uci_week03 import add_value, audit, choose_meters, is_transition_day, new_stats, split_for


class AuditWeek03Tests(unittest.TestCase):
    def test_decimal_missing_nonfinite_and_negative_are_separate(self):
        stats = new_stats()
        for value in ["1,23456789", "", "bad", "nan", "inf", "-1", "0"]:
            add_value(stats, value)
        self.assertEqual((7, 1, 1, 2, 1, 1, 1), tuple(stats[key] for key in
                         ["count", "missing", "invalid", "nonfinite", "negative", "zero", "positive"]))
        self.assertEqual(1.23456789, stats["max_kw"])

    def test_lexicographic_selection_not_highest_consumption(self):
        training = {meter: new_stats() for meter in ["MT_002", "MT_001", "MT_003"]}
        for meter, value in zip(training, ["999", "1", "0"]):
            add_value(training[meter], value)
        selected, eligible = choose_meters(training, 1, 0.95)
        self.assertEqual(["MT_001"], selected)
        self.assertEqual(["MT_001", "MT_002"], eligible)

    def test_fail_instead_of_relaxing_rule(self):
        with self.assertRaises(ValueError):
            choose_meters({"MT_001": new_stats()}, 20, 0.95)
        with self.assertRaises(ValueError):
            choose_meters({}, 0, 0.95)

    def test_split_boundaries_and_no_overlap(self):
        plan = {"train_percent": 60, "validation_percent": 20}
        actual = [split_for(index, 10, plan) for index in range(10)]
        self.assertEqual(["train"] * 6 + ["validation"] * 2 + ["test"] * 2, actual)
        actual = [split_for(index, 17376, plan) for index in range(17376)]
        self.assertEqual([10425, 3475, 3476], [actual.count(key) for key in ["train", "validation", "test"]])

    def test_dst_day_mask_is_not_naive_utc_conversion(self):
        zone = ZoneInfo("Europe/Lisbon")
        self.assertTrue(is_transition_day(date(2014, 3, 30), zone))
        self.assertTrue(is_transition_day(date(2014, 10, 26), zone))
        self.assertFalse(is_transition_day(date(2014, 3, 29), zone))

    def test_end_to_end_subset_and_future_does_not_change_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            start = datetime(2014, 1, 1)
            source, archive = root / "LD2011_2014.txt", root / "source.zip"
            plan = {"start_inclusive": str(start), "end_exclusive": str(start + timedelta(minutes=150)),
                    "interval_minutes": 15, "train_percent": 60, "validation_percent": 20,
                    "source_timezone": "Europe/Lisbon", "exclude_dst_days_from_selection": True,
                    "meter_count": 1, "minimum_train_positive_ratio": .95}
            def run(future):
                with source.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.writer(handle, delimiter=";")
                    writer.writerow(["", "MT_001", "MT_002"])
                    for index in range(10):
                        writer.writerow([str(start + timedelta(minutes=15 * index)),
                                         "1,23456789" if index < 6 else future, "9"])
                with zipfile.ZipFile(archive, "w") as bundle:
                    bundle.write(source, "LD2011_2014.txt")
                return audit(source, archive, plan, root / "subset.csv", root / "audit.json")
            first = run("0")
            second = run("99999")
            self.assertEqual(first["selected_meters"], second["selected_meters"])
            self.assertEqual(first["training_selection_statistics"], second["training_selection_statistics"])
            self.assertEqual(10, second["subset"]["readings"])
            with (root / "subset.csv").open(encoding="utf-8", newline="") as handle:
                records = list(csv.DictReader(handle))
            self.assertEqual("1.23456789", records[0]["power_kw"])
            self.assertEqual("99999", records[-1]["power_kw"])
            self.assertEqual("2014-01-01 00:00:00", records[0]["source_local_time"])
            self.assertEqual("test", records[-1]["split"])
            self.assertFalse(second["subset"]["ready_for_current_producer"])
            self.assertTrue(json.loads((root / "audit.json").read_text())["source"]["archive_member_matches"])
            source.write_text("changed", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs from archive"):
                audit(source, archive, plan, root / "subset.csv", root / "audit.json")


if __name__ == "__main__":
    unittest.main()
