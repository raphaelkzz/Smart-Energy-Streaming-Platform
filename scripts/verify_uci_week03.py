"""Independently compare every selected measurement to the original source."""

import csv
import hashlib
import json
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    report_path = ROOT / "research/week03/data_audit.json"
    audit = json.loads(report_path.read_text(encoding="utf-8"))
    plan = audit["plan"]
    source = ROOT / audit["source"]["path"]
    subset = ROOT / audit["subset"]["path"]
    assert file_hash(source) == audit["source"]["sha256"], "Source changed"
    assert file_hash(subset) == audit["subset"]["sha256"], "Subset changed"
    start = datetime.fromisoformat(plan["start_inclusive"])
    end = datetime.fromisoformat(plan["end_exclusive"])
    total = int((end - start).total_seconds() / (60 * plan["interval_minutes"]))
    train_end = start + timedelta(minutes=plan["interval_minutes"] * (total * plan["train_percent"] // 100))
    validation_end = train_end + timedelta(minutes=plan["interval_minutes"] * (total * plan["validation_percent"] // 100))
    expected_meters = audit["selected_meters"]
    counts = Counter()
    keys = set()
    flagged = 0
    # No auditor functions imported; compare every emitted text value directly.
    with source.open(encoding="utf-8-sig", newline="") as raw, subset.open(encoding="utf-8", newline="") as prepared:
        source_reader = csv.reader(raw, delimiter=";")
        header = next(source_reader)
        indexes = [header.index(meter) for meter in expected_meters]
        output_reader = csv.DictReader(prepared)
        assert output_reader.fieldnames == ["meter_id", "source_local_time", "power_kw", "split", "source_day_quality"]
        for row in source_reader:
            label = row[0].strip()
            timestamp = datetime.strptime(label, "%Y-%m-%d %H:%M:%S")
            if not start <= timestamp < end:
                continue
            expected_split = "train" if timestamp < train_end else "validation" if timestamp < validation_end else "test"
            expected_flag = "dst_transition_day" if str(timestamp.date()) in audit["dst_days"] else "regular"
            for meter, index in zip(expected_meters, indexes):
                record = next(output_reader)
                key = (meter, label)
                assert key not in keys, f"Duplicate key: {key}"
                keys.add(key)
                assert record["meter_id"] == meter and record["source_local_time"] == label
                assert record["power_kw"] == row[index].strip().replace(",", "."), key
                assert record["split"] == expected_split, key
                assert record["source_day_quality"] == expected_flag, key
                counts[expected_split] += 1
                flagged += expected_flag != "regular"
        assert next(output_reader, None) is None, "Unexpected extra output rows"
    assert len(keys) == total * len(expected_meters) == audit["subset"]["readings"]
    assert flagged == audit["subset"]["dst_flagged_readings"]
    result = {"verified": True, "date": date.today().isoformat(), "compared_readings": len(keys),
              "unique_keys": len(keys), "split_counts": dict(counts), "dst_flagged_readings": flagged,
              "exact_normalized_value_strings_match_source": True, "extra_or_missing_rows": 0,
              "audit_report_sha256": file_hash(report_path), "verification_script_sha256": file_hash(Path(__file__)),
              "scope": "Offline subset fidelity and declared split/mask only; not streaming E2E or real-world anomaly accuracy."}
    (ROOT / "research/week03/verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
