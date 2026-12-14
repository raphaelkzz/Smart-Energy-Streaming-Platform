"""Audit the original UCI file and prepare a source-faithful research subset.

Standard library only; timezone data for Europe/Lisbon must be available.
Does not modify producer configuration, raw input or the legacy seven-day CSV.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import zipfile
from collections import Counter
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]


def digest_stream(handle):
    result = hashlib.sha256()
    for block in iter(lambda: handle.read(1024 * 1024), b""):
        result.update(block)
    return result.hexdigest()


def digest(path):
    with path.open("rb") as handle:
        return digest_stream(handle)


def new_stats():
    return {"count": 0, "missing": 0, "invalid": 0, "nonfinite": 0,
            "negative": 0, "zero": 0, "positive": 0,
            "min_kw": None, "max_kw": None}


def add_value(stats, text):
    stats["count"] += 1
    if not text.strip():
        stats["missing"] += 1
        return
    try:
        value = float(text.replace(",", "."))
    except ValueError:
        stats["invalid"] += 1
        return
    if not math.isfinite(value):
        stats["nonfinite"] += 1
        return
    stats["negative" if value < 0 else "positive" if value > 0 else "zero"] += 1
    stats["min_kw"] = value if stats["min_kw"] is None else min(stats["min_kw"], value)
    stats["max_kw"] = value if stats["max_kw"] is None else max(stats["max_kw"], value)


def split_for(index, size, plan):
    train_end = size * plan["train_percent"] // 100
    validation_end = train_end + size * plan["validation_percent"] // 100
    return "train" if index < train_end else "validation" if index < validation_end else "test"


def is_transition_day(day, zone):
    # Read offsets around the entire civil day; never localize ambiguous samples.
    before = datetime.combine(day, time(), tzinfo=zone).utcoffset()
    after = datetime.combine(day + timedelta(days=1), time(), tzinfo=zone).utcoffset()
    return before != after


def choose_meters(training, count, minimum_ratio):
    if count <= 0 or not 0 <= minimum_ratio <= 1:
        raise ValueError("Invalid meter count or positive ratio")
    eligible = []
    for meter, stats in sorted(training.items()):
        if (stats["count"] and
                not any(stats[key] for key in ("missing", "invalid", "nonfinite", "negative")) and
                stats["positive"] / stats["count"] >= minimum_ratio):
            eligible.append(meter)
    if len(eligible) < count:
        raise ValueError(f"Only {len(eligible)} eligible training meters; requested {count}")
    return eligible[:count], eligible


def read_rows(source):
    with source.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=";")
        header = next(reader)
        yield [value.strip() for value in header]
        yield from reader


def audit(source, archive, plan, output, report):
    start = datetime.fromisoformat(plan["start_inclusive"])
    end = datetime.fromisoformat(plan["end_exclusive"])
    step = timedelta(minutes=plan["interval_minutes"])
    if start.tzinfo or end.tzinfo or end <= start or (end - start) % step:
        raise ValueError("Expected a positive, regular, timezone-naive source-label range")
    size = (end - start) // step
    if not (0 < plan["train_percent"] < 100 and 0 < plan["validation_percent"] and
            plan["train_percent"] + plan["validation_percent"] < 100):
        raise ValueError("Invalid split percentages")
    zone = ZoneInfo(plan["source_timezone"])
    if (output.resolve() in (source.resolve(), archive.resolve(), report.resolve()) or
            report.resolve() in (source.resolve(), archive.resolve())):
        raise ValueError("Output must not overwrite source, archive or report")

    print("Verifying archive and extracted source SHA-256...", flush=True)
    source_hash = digest(source)
    with zipfile.ZipFile(archive) as bundle:
        members = [item for item in bundle.infolist() if item.filename == "LD2011_2014.txt"]
        if len(members) != 1:
            raise ValueError("Archive must contain exactly one LD2011_2014.txt")
        with bundle.open(members[0]) as handle:
            member_hash = digest_stream(handle)  # Also checks ZIP CRC at EOF.
    if source_hash != member_hash:
        raise ValueError("Extracted source differs from archive member")

    rows = read_rows(source)
    header = next(rows)
    meters = header[1:]
    if not meters or len(set(meters)) != len(meters) or any(not meter for meter in meters):
        raise ValueError("Empty or duplicate meter IDs")
    overall = {meter: new_stats() for meter in meters}
    training = {meter: new_stats() for meter in meters}
    overall_list = list(overall.values())
    training_list = list(training.values())
    quality = Counter(rows=0, blank_rows=0, malformed_rows=0, invalid_timestamps=0,
                      duplicate_timestamps=0, nonincreasing_timestamps=0,
                      non_15min_steps=0, unaligned_timestamps=0, subset_intervals=0)
    seen = set()
    days = Counter()
    transition_days = {}
    previous = first = last = None
    dst_cache = {}
    split_bounds = {}
    print("Scanning complete source (370 columns, bounded-memory pass)...", flush=True)
    for row in rows:
        quality["rows"] += 1
        if not row:
            quality["blank_rows"] += 1
            continue
        if len(row) != len(header):
            quality["malformed_rows"] += 1
            continue
        try:
            timestamp = datetime.strptime(row[0].strip(), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            quality["invalid_timestamps"] += 1
            continue
        if timestamp in seen:
            quality["duplicate_timestamps"] += 1
        seen.add(timestamp)
        if previous is not None:
            quality["nonincreasing_timestamps"] += timestamp <= previous
            quality["non_15min_steps"] += timestamp - previous != step
        quality["unaligned_timestamps"] += bool(timestamp.second or timestamp.minute % plan["interval_minutes"])
        previous = last = timestamp
        if first is None:
            first = timestamp
        day = timestamp.date()
        days[day.isoformat()] += 1
        if day not in dst_cache:
            dst_cache[day] = is_transition_day(day, zone)
        in_subset = start <= timestamp < end
        split = split_for((timestamp - start) // step, size, plan) if in_subset else None
        if in_subset:
            quality["subset_intervals"] += 1
            bounds = split_bounds.setdefault(split, {"start": str(timestamp), "end": str(timestamp), "intervals": 0})
            bounds["end"] = str(timestamp)
            bounds["intervals"] += 1
        train_sample = split == "train" and not (plan["exclude_dst_days_from_selection"] and dst_cache[day])
        values = row[1:]
        for index, value in enumerate(values):
            add_value(overall_list[index], value)
            if train_sample:
                add_value(training_list[index], value)
        if dst_cache[day]:
            dst = transition_days.setdefault(day.isoformat(), {"rows": 0, "all_zero_labels": [], "hour_01_zero_meter_counts": {}})
            dst["rows"] += 1
            zero_count = sum(value.strip().replace(",", ".") in ("0", "0.0") for value in values)
            if timestamp.hour == 1:
                dst["hour_01_zero_meter_counts"][str(timestamp)] = zero_count
            if zero_count == len(meters):
                dst["all_zero_labels"].append(str(timestamp))
        if quality["rows"] % 40000 == 0:
            print(f"Scanned {quality['rows']:,} intervals", flush=True)

    errors = [key for key in ("blank_rows", "malformed_rows", "invalid_timestamps",
              "duplicate_timestamps", "nonincreasing_timestamps", "non_15min_steps", "unaligned_timestamps") if quality[key]]
    if errors or quality["subset_intervals"] != size:
        raise ValueError(f"Source structure failed: {dict(quality)}; errors={errors}")
    selected, eligible = choose_meters(training, plan["meter_count"], plan["minimum_train_positive_ratio"])
    print("Selected using training only:", ", ".join(selected), flush=True)
    indexes = [header.index(meter) for meter in selected]
    selected_stats = {split: {meter: new_stats() for meter in selected} for split in ("train", "validation", "test")}
    output.parent.mkdir(parents=True, exist_ok=True)
    written = flagged = 0
    rows = read_rows(source)
    next(rows)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["meter_id", "source_local_time", "power_kw", "split", "source_day_quality"])
        for row in rows:
            timestamp = datetime.strptime(row[0].strip(), "%Y-%m-%d %H:%M:%S")
            if not start <= timestamp < end:
                continue
            split = split_for((timestamp - start) // step, size, plan)
            flag = "dst_transition_day" if dst_cache[timestamp.date()] else "regular"
            for meter, index in zip(selected, indexes):
                value = row[index].strip().replace(",", ".")
                add_value(selected_stats[split][meter], value)
                writer.writerow([meter, str(timestamp), value, split, flag])
                written += 1
                flagged += flag != "regular"
    assert written == size * len(selected)
    result = {
        "plan": plan, "python": platform.python_version(), "audit_script_sha256": digest(Path(__file__)),
        "source": {"path": source.relative_to(ROOT).as_posix() if source.is_relative_to(ROOT) else str(source),
                   "bytes": source.stat().st_size, "sha256": source_hash,
                   "archive_bytes": archive.stat().st_size, "archive_sha256": digest(archive),
                   "archive_member_sha256": member_hash, "archive_member_matches": True,
                   "first_label": str(first), "last_label": str(last), "meter_count": len(meters)},
        "quality": dict(quality), "day_row_count_distribution": dict(Counter(days.values())),
        "partial_days": {day: count for day, count in days.items() if count != 96},
        "dst_days": transition_days, "all_meter_statistics": overall,
        "training_selection_statistics": training, "eligible_meter_count": len(eligible),
        "selected_meters": selected, "splits": split_bounds,
        "selected_statistics_by_split": selected_stats,
        "subset": {"path": output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else str(output),
                   "sha256": digest(output), "bytes": output.stat().st_size,
                   "readings": written, "dst_flagged_readings": flagged,
                   "raw_values_preserved": True, "utc_conversion_applied": False,
                   "ready_for_current_producer": False},
    }
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"quality": result["quality"], "subset": result["subset"], "splits": split_bounds}, indent=2), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data/raw/uci-electricity/LD2011_2014.txt")
    parser.add_argument("--archive", type=Path, default=ROOT / "data/raw/electricityloaddiagrams20112014.zip")
    parser.add_argument("--plan", type=Path, default=ROOT / "research/week03/selection_plan.json")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/week03/uci_2014_h1_20meters.csv")
    parser.add_argument("--report", type=Path, default=ROOT / "research/week03/data_audit.json")
    args = parser.parse_args()
    audit(args.source.resolve(), args.archive.resolve(), json.loads(args.plan.read_text(encoding="utf-8")),
          args.output.resolve(), args.report.resolve())


if __name__ == "__main__":
    main()
