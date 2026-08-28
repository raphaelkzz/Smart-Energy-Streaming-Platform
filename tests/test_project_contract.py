from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ProjectContractTests(unittest.TestCase):
    def test_dashboard_is_valid_json(self) -> None:
        dashboard = ROOT / "grafana" / "dashboards" / "smart-energy-overview.json"
        parsed = json.loads(dashboard.read_text(encoding="utf-8"))
        self.assertEqual(parsed["uid"], "smart-energy-overview")
        self.assertGreaterEqual(len(parsed["panels"]), 6)

    def test_topic_contract_is_consistent(self) -> None:
        compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
        flink = (ROOT / "flink" / "sql" / "pipeline.sql").read_text(encoding="utf-8")
        clickhouse = (ROOT / "clickhouse" / "init" / "001_schema.sql").read_text(
            encoding="utf-8"
        )
        topics = {
            "energy.meter.raw.v1",
            "energy.meter.valid.v1",
            "energy.meter.15m.v1",
            "energy.dlq.v1",
        }
        for topic in topics:
            self.assertIn(topic, compose)
            self.assertIn(topic, flink)
        for topic in topics - {"energy.meter.raw.v1"}:
            self.assertIn(topic, clickhouse)

    def test_project_uses_pinned_images(self) -> None:
        compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
        self.assertNotIn("image: latest", compose)
        self.assertNotIn(":latest", compose)

    def test_sql_contains_quality_and_event_time_controls(self) -> None:
        sql = (ROOT / "flink" / "sql" / "pipeline.sql").read_text(encoding="utf-8")
        self.assertIn("WATERMARK FOR event_ts", sql)
        self.assertIn("ROW_NUMBER() OVER", sql)
        self.assertIn("negative_power_kw", sql)
        self.assertIn("TUMBLE", sql)


if __name__ == "__main__":
    unittest.main()
