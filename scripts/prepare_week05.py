"""Prepare a verified, ordered UCI replay and independent per-window reference."""

import argparse
import csv
import json
import re
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from plan_replay_week04 import ROOT, digest, encoded, normalize


def prepare(intervals, run_id):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", run_id):
        raise ValueError("run_id must contain only letters, digits, dot, underscore or dash")
    plan = json.loads((ROOT / "research/week04/replay_plan.json").read_text(encoding="utf-8"))
    audit = json.loads((ROOT / "research/week03/data_audit.json").read_text(encoding="utf-8"))
    source = ROOT / plan["source_subset"]
    if digest(source) != plan["source_sha256"]:
        raise ValueError("Week-3 dataset checksum mismatch")
    total_intervals = audit["quality"]["subset_intervals"]
    if not 1 <= intervals <= total_intervals:
        raise ValueError(f"intervals must be from 1 to {total_intervals}")
    meters = audit["selected_meters"]
    output = ROOT / "artifacts/week05"
    output.mkdir(parents=True, exist_ok=True)
    schedule_path = output / f"{run_id}.jsonl"
    expected_path = output / f"{run_id}.expected.jsonl"
    sequence = 0
    start = datetime.fromisoformat(plan["source_start"])
    with source.open(encoding="utf-8", newline="") as handle, schedule_path.open("wb") as schedule, expected_path.open("wb") as expected:
        for index, row in enumerate(csv.DictReader(handle)):
            if index >= intervals * len(meters):
                break
            slot, meter_index = divmod(index, len(meters))
            label = str(start + timedelta(minutes=15 * slot))
            if row["meter_id"] != meters[meter_index] or row["source_local_time"] != label:
                raise ValueError(f"Unexpected source order at row {index + 1}")
            event = normalize(row, plan)
            schedule.write(encoded({"run_id": run_id, "delivery_seq": sequence, "partition": 0, "event": event}))
            expected.write(encoded({"meter_id": event["meter_id"], "window_start_ms": event["event_time_ms"],
                                    "window_end_ms": event["interval_end_ms"], "reading_count": 1,
                                    "avg_kw": event["power_kw"], "min_kw": event["power_kw"],
                                    "max_kw": event["power_kw"], "energy_kwh": str(Decimal(event["power_kw"]) / 4)}))
            sequence += 1
        last_end = event["interval_end_ms"]
        first_tail = ((last_end + plan["watermark_lag_ms"]) // plan["interval_ms"] + 1) * plan["interval_ms"]
        for round_number in range(plan["tail_rounds"]):
            for meter in meters:
                stamp = first_tail + round_number * plan["interval_ms"]
                tail = {"schema_version": 2, "record_kind": "tail", "meter_id": meter,
                        "event_id": f"tail:{meter}:{stamp}", "event_time_ms": stamp,
                        "interval_end_ms": stamp + plan["interval_ms"], "power_kw": "0"}
                schedule.write(encoded({"run_id": run_id, "delivery_seq": sequence, "partition": 0, "event": tail}))
                sequence += 1
    manifest = {"run_id": run_id, "intervals": intervals, "meter_count": len(meters),
                "expected_windows": intervals * len(meters), "messages": sequence,
                "source_sha256": plan["source_sha256"], "schedule_sha256": digest(schedule_path),
                "expected_sha256": digest(expected_path), "schedule": str(schedule_path.relative_to(ROOT)),
                "reference": str(expected_path.relative_to(ROOT))}
    (output / f"{run_id}.manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intervals", type=int, default=17376)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    prepare(args.intervals, args.run_id)
