"""Validate all week-3 rows and build small, deterministic offline replay fixtures.

No broker, sleeps, Docker operations, or edits to the existing producer.
The oracle is a design model, not an emulation of Flink's runtime scheduler.
"""

import copy
import csv
import hashlib
import json
import platform
import random
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def event_id(plan, meter, label):
    return hashlib.sha256(f"{plan['source_sha256']}|{meter}|{label}|2".encode()).hexdigest()


def normalize(row, plan):
    source_start = datetime.fromisoformat(plan["source_start"])
    label = datetime.fromisoformat(row["source_local_time"])
    offset = (label - source_start) // timedelta(milliseconds=plan["interval_ms"])
    if source_start + timedelta(milliseconds=offset * plan["interval_ms"]) != label:
        raise ValueError("Unaligned source label")
    if not source_start <= label < datetime.fromisoformat(plan["source_end_exclusive"]):
        raise ValueError("Source label outside selected period")
    power = Decimal(row["power_kw"])
    if not power.is_finite() or power < 0:
        raise ValueError("Invalid source power")
    anchor = datetime.fromisoformat(plan["simulation_start"])
    if anchor.utcoffset() != timedelta(0):
        raise ValueError("Simulation anchor must have an explicit UTC offset")
    start_ms = int(anchor.timestamp() * 1000) + offset * plan["interval_ms"]
    return {
        "schema_version": 2,
        "dataset_id": plan["source_sha256"],
        "event_id": event_id(plan, row["meter_id"], row["source_local_time"]),
        "meter_id": row["meter_id"],
        "source_local_time": row["source_local_time"],
        "time_basis": plan["time_basis"],
        "event_time_ms": start_ms,
        "interval_end_ms": start_ms + plan["interval_ms"],
        "power_kw": row["power_kw"],
        "split": row["split"],
        "source_day_quality": row["source_day_quality"],
        "consumption_evaluation_eligible": row["source_day_quality"] == "regular",
        "record_kind": "measurement",
    }


def make_schedule(events, plan, scenario):
    """Delay delivery positions, never change a delayed event's measurement time."""
    messages = copy.deepcopy(events)
    if scenario == "C1_duplicate":
        positions = random.Random(plan["seed"]).sample(range(len(messages)), plan["fixture_duplicate_count"])
        for index in sorted(positions, reverse=True):
            messages.insert(index + 1, copy.deepcopy(messages[index]))
    elif scenario == "C1_conflict":
        conflict = copy.deepcopy(messages[0])
        conflict["power_kw"] = str(Decimal(conflict["power_kw"]) + 1)
        messages.insert(1, conflict)
    elif scenario in ("C2_open_window", "C2_closed_window"):
        delayed = messages.pop(0)
        slots = 1 if scenario == "C2_open_window" else 2
        release = delayed["event_time_ms"] + slots * plan["interval_ms"]
        position = next(i for i, event in enumerate(messages) if event["event_time_ms"] > release)
        messages.insert(position, delayed)
    elif scenario == "C4_invalid":
        invalid = []
        for key, value in [("event_id", None), ("schema_version", 99), ("power_kw", "-1"), ("power_kw", "NaN")]:
            event = copy.deepcopy(messages[0])
            event[key] = value
            invalid.append(event)
        messages = invalid + messages
    elif scenario not in ("C0_ordered", "C3_no_tail"):
        raise ValueError(f"Unknown scenario: {scenario}")
    if scenario != "C3_no_tail":
        end = max(event["interval_end_ms"] for event in events)
        # Aligned tail times strictly beyond the evaluation end + watermark lag.
        first_tail = ((end + plan["watermark_lag_ms"]) // plan["interval_ms"] + 1) * plan["interval_ms"]
        for round_number in range(plan["tail_rounds"]):
            for meter in sorted({event["meter_id"] for event in events}):
                stamp = first_tail + round_number * plan["interval_ms"]
                messages.append({"schema_version": 2, "record_kind": "tail", "meter_id": meter,
                                 "event_id": f"tail:{meter}:{stamp}", "event_time_ms": stamp,
                                 "interval_end_ms": stamp + plan["interval_ms"], "power_kw": "0"})
    return [{"run_id": f"week04-{scenario}", "delivery_seq": sequence, "partition": 0,
             "event": event} for sequence, event in enumerate(messages)]


def reference(schedule, plan):
    """Single-partition, on-event watermark reference; no automatic EOF flush."""
    seen, accepted = {}, {}
    counts = Counter({key: 0 for key in ["invalid", "duplicate", "conflict", "late", "tail"]})
    watermark = -1
    for expected_sequence, message in enumerate(schedule):
        if message["delivery_seq"] != expected_sequence or message["partition"] != 0:
            raise ValueError("Oracle requires ordered delivery on partition zero")
        event = message["event"]
        try:
            power = Decimal(event["power_kw"])
            valid = (event["schema_version"] == 2 and bool(event["event_id"])
                     and bool(event["meter_id"]) and power.is_finite() and power >= 0
                     and type(event["event_time_ms"]) is int
                     and event["event_time_ms"] % plan["interval_ms"] == 0
                     and event["interval_end_ms"] == event["event_time_ms"] + plan["interval_ms"]
                     and event["record_kind"] in ("measurement", "tail"))
        except (KeyError, InvalidOperation, TypeError, ValueError):
            valid = False
        if not valid:
            counts["invalid"] += 1
            continue
        if event["record_kind"] == "tail":
            counts["tail"] += 1
        elif event["event_id"] in seen:
            counts["duplicate" if event == seen[event["event_id"]] else "conflict"] += 1
            continue
        elif event["interval_end_ms"] <= watermark:
            counts["late"] += 1
            continue
        else:
            seen[event["event_id"]] = event
            key = (event["meter_id"], event["event_time_ms"])
            if key in accepted:
                raise ValueError("Different IDs for the same measurement window")
            accepted[key] = event
        watermark = max(watermark, event["event_time_ms"] - plan["watermark_lag_ms"])
    closed = [event for event in accepted.values() if event["interval_end_ms"] <= watermark]
    rows = [{"meter_id": event["meter_id"], "window_start_ms": event["event_time_ms"],
             "window_end_ms": event["interval_end_ms"], "reading_count": 1,
             "avg_kw": event["power_kw"], "min_kw": event["power_kw"], "max_kw": event["power_kw"],
             "energy_kwh": str(Decimal(event["power_kw"]) / 4)}
            for event in sorted(closed, key=lambda event: (event["event_time_ms"], event["meter_id"]))]
    return {"counts": dict(counts), "accepted_unique": len(accepted), "closed_windows": len(closed),
            "open_windows": len(accepted) - len(closed), "final_watermark_ms": watermark,
            "energy_kwh": str(sum((Decimal(row["energy_kwh"]) for row in rows), Decimal(0))),
            "windows": rows}


def build(root=ROOT):
    plan_path = root / "research/week04/replay_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    audit_path = root / "research/week03/data_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    source = root / plan["source_subset"]
    if digest(source) != plan["source_sha256"] or plan["source_sha256"] != audit["subset"]["sha256"]:
        raise ValueError("Week-3 source checksum changed")
    if (plan["source_start"] != audit["plan"]["start_inclusive"]
            or plan["source_end_exclusive"] != audit["plan"]["end_exclusive"]):
        raise ValueError("Week-3 period changed")
    meters = audit["selected_meters"]
    intervals = audit["quality"]["subset_intervals"]
    train_end = intervals * audit["plan"]["train_percent"] // 100
    validation_end = train_end + intervals * audit["plan"]["validation_percent"] // 100
    counts, eligible_counts = Counter(), Counter()
    canonical_hash = hashlib.sha256()
    fixture, boundary_examples = [], []
    seen_ids = set()
    row_count = 0
    start = datetime.fromisoformat(plan["source_start"])
    with source.open(encoding="utf-8", newline="") as handle:
        for index, row in enumerate(csv.DictReader(handle)):
            slot, meter_index = divmod(index, len(meters))
            expected_label = str(start + timedelta(milliseconds=slot * plan["interval_ms"]))
            split = "train" if slot < train_end else "validation" if slot < validation_end else "test"
            quality = "dst_transition_day" if expected_label[:10] in audit["dst_days"] else "regular"
            if (row["meter_id"], row["source_local_time"], row["split"], row["source_day_quality"]) != (
                    meters[meter_index], expected_label, split, quality):
                raise ValueError(f"Unexpected grid/split/quality at row {index + 1}")
            event = normalize(row, plan)
            if event["event_id"] in seen_ids:
                raise ValueError("Duplicate canonical ID")
            seen_ids.add(event["event_id"])
            canonical_hash.update(encoded(event))
            counts[split] += 1
            eligible_counts[split] += event["consumption_evaluation_eligible"]
            if slot < plan["fixture_intervals"]:
                fixture.append(event)
            if meter_index == 0 and (slot in (0, train_end - 1, train_end, validation_end - 1,
                                             validation_end, intervals - 1)
                                    or row["source_local_time"] in ("2014-03-30 00:00:00", "2014-03-30 01:00:00")):
                boundary_examples.append(event)
            row_count += 1
    if row_count != intervals * len(meters) or row_count != audit["subset"]["readings"]:
        raise ValueError("Missing or extra source rows")
    output = root / plan["output_directory"]
    output.mkdir(parents=True, exist_ok=True)
    scenarios = {}
    for name in ["C0_ordered", "C1_duplicate", "C1_conflict", "C2_open_window",
                 "C2_closed_window", "C3_no_tail", "C4_invalid"]:
        schedule = make_schedule(fixture, plan, name)
        expected = reference(schedule, plan)
        schedule_path = output / f"{name}.jsonl"
        expected_path = output / f"{name}.expected.json"
        schedule_path.write_bytes(b"".join(encoded(row) for row in schedule))
        expected_path.write_bytes(encoded(expected))
        scenarios[name] = {"messages": len(schedule), "schedule_sha256": digest(schedule_path),
                           "expected_sha256": digest(expected_path),
                           **{key: value for key, value in expected.items() if key != "windows"}}
    baseline = scenarios["C0_ordered"]
    if baseline["closed_windows"] != len(fixture) or baseline["open_windows"] != 0:
        raise ValueError("Tail did not close the complete fixture")
    for name in ("C1_duplicate", "C1_conflict", "C2_open_window", "C4_invalid"):
        if (scenarios[name]["closed_windows"], scenarios[name]["energy_kwh"]) != (len(fixture), baseline["energy_kwh"]):
            raise ValueError(f"Unexpected reference outcome: {name}")
    if scenarios["C2_closed_window"]["counts"]["late"] != 1 or scenarios["C3_no_tail"]["open_windows"] != 2 * len(meters):
        raise ValueError("Late/tail boundary check failed")
    report = {"contract_version": plan["contract_version"], "python": platform.python_version(),
              "scope": "Offline contract and seven small replay fixtures; no streaming E2E or benchmark.",
              "plan_sha256": digest(plan_path), "script_sha256": digest(Path(__file__)),
              "week03_audit_sha256": digest(audit_path), "subset_sha256": digest(source),
              "canonical_event_stream_sha256": canonical_hash.hexdigest(),
              "validated_readings": row_count, "unique_event_ids": len(seen_ids),
              "split_counts": dict(counts), "consumption_evaluation_counts": dict(eligible_counts),
              "dst_masked_readings": row_count - sum(eligible_counts.values()),
              "fixture_readings": len(fixture), "boundary_examples": boundary_examples, "scenarios": scenarios}
    (root / "research/week04/verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key not in ("boundary_examples", "scenarios")}, indent=2))
    print(json.dumps(scenarios, indent=2))
    return report


if __name__ == "__main__":
    build()
