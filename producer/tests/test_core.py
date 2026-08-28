from __future__ import annotations

import random
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import (
    FaultConfig,
    Reading,
    deterministic_event_id,
    energy_kwh,
    inject_faults,
    iter_readings,
    validate_reading,
)


class CoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reading = Reading(
            meter_id="MT_001",
            event_time=datetime(2026, 8, 26, tzinfo=timezone.utc),
            power_kw=4.0,
        )

    def test_event_id_is_deterministic(self) -> None:
        self.assertEqual(
            deterministic_event_id(self.reading),
            deterministic_event_id(self.reading),
        )

    def test_energy_conversion_for_15_minutes(self) -> None:
        self.assertEqual(energy_kwh(4.0), 1.0)

    def test_validation_rejects_negative_power(self) -> None:
        invalid = Reading("MT_001", self.reading.event_time, -0.1)
        self.assertIn("negative_power_kw", validate_reading(invalid))

    def test_fault_injection_can_be_deterministic(self) -> None:
        config = FaultConfig(duplicate_rate=1, late_rate=1, invalid_rate=1, anomaly_rate=0)
        modified, duplicate, flags = inject_faults(self.reading, config, random.Random(1))
        self.assertTrue(duplicate)
        self.assertLess(modified.power_kw, 0)
        self.assertIn("injected_late", flags)

    def test_anomaly_injection_exceeds_pipeline_threshold(self) -> None:
        config = FaultConfig(anomaly_rate=1)
        modified, _, flags = inject_faults(self.reading, config, random.Random(1))
        self.assertGreaterEqual(modified.power_kw, 60.0)
        self.assertIn("injected_anomaly", flags)

    def test_reads_long_format_csv(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "readings.csv"
            path.write_text(
                "meter_id,event_time,power_kw\nMT_001,2026-08-26T00:00:00Z,1.25\n",
                encoding="utf-8",
            )
            rows = list(iter_readings(path))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].meter_id, "MT_001")
        self.assertEqual(rows[0].power_kw, 1.25)

    def test_reads_uci_wide_format(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "uci.txt"
            path.write_text(
                "timestamp;MT_001;MT_002\n2014-01-01 00:15:00;1,25;2,50\n",
                encoding="utf-8",
            )
            rows = list(iter_readings(path))
        self.assertEqual([row.power_kw for row in rows], [1.25, 2.5])


if __name__ == "__main__":
    unittest.main()
