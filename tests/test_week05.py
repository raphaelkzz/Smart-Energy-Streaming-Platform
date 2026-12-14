"""Small deterministic checks for the week-5 UCI replay preparation."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_week05 import prepare  # noqa: E402


class Week05PreparationTests(unittest.TestCase):
    @unittest.skipUnless((ROOT / "artifacts/week03/uci_2014_h1_20meters.csv").exists(),
                         "Generate the week-3 UCI subset to run this integration-preparation test")
    def test_two_intervals_and_tail(self):
        run_id = "week05-unit-check"
        manifest = prepare(2, run_id)
        self.assertEqual(manifest["expected_windows"], 40)
        self.assertEqual(manifest["messages"], 80)
        directory = ROOT / "artifacts/week05"
        schedule = [json.loads(line) for line in (directory / f"{run_id}.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["delivery_seq"] for row in schedule], list(range(80)))
        self.assertTrue(all(row["partition"] == 0 for row in schedule))
        self.assertEqual(sum(row["event"]["record_kind"] == "measurement" for row in schedule), 40)
        self.assertEqual(sum(row["event"]["record_kind"] == "tail" for row in schedule), 40)

    def test_reject_invalid_run_id(self):
        with self.assertRaises(ValueError):
            prepare(1, "bad/run")


if __name__ == "__main__":
    unittest.main()
