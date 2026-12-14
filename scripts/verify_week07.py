"""Compare RisingWave's closed 15-minute windows with the same offline UCI oracle."""

import argparse
import json
import re
import subprocess
import time
from decimal import Decimal

from verify_week05 import ROOT


def rw_query(sql):
    result = subprocess.run(
        ["docker", "compose", "--profile", "week07", "run", "--rm", "--no-deps",
         "week07-psql", "-h", "risingwave", "-p", "4566", "-U", "root", "-d", "dev",
         "-A", "-t", "-F", "\t", "-v", "ON_ERROR_STOP=1", "-c", sql],
        cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8")
    return result.stdout.strip()


def verify(run_id, timeout):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", run_id):
        raise ValueError("Unsafe run ID")
    base = ROOT / "artifacts/week05"
    manifest = json.loads((base / f"{run_id}.manifest.json").read_text(encoding="utf-8"))
    expected = {}
    for line in (base / f"{run_id}.expected.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        key = (row["meter_id"], row["window_start_ms"])
        if key in expected:
            raise AssertionError(f"Duplicate reference key: {key}")
        expected[key] = row
    if len(expected) != manifest["expected_windows"]:
        raise AssertionError("Reference count does not match manifest")
    deadline = time.monotonic() + timeout
    count = 0
    while True:
        count = int(rw_query(f"SELECT count(*) FROM meter_15m_week07 WHERE run_id = '{run_id}'"))
        if count >= len(expected) or time.monotonic() >= deadline:
            break
        time.sleep(2)
    rows = rw_query(
        "SELECT meter_id, EXTRACT(EPOCH FROM window_start) * 1000, "
        "EXTRACT(EPOCH FROM window_end) * 1000, avg_kw, min_kw, max_kw, "
        "energy_kwh, reading_count FROM meter_15m_week07 "
        f"WHERE run_id = '{run_id}'")
    actual = {}
    for line in rows.splitlines():
        fields = line.split("\t")
        if len(fields) != 8:
            raise ValueError(f"Unexpected RisingWave row: {line}")
        meter, start, end, avg, minimum, maximum, energy, count_value = fields
        key = (meter, int(Decimal(start)))
        if key in actual:
            raise AssertionError(f"Duplicate RisingWave key: {key}")
        actual[key] = {"window_end_ms": int(Decimal(end)), "avg_kw": avg,
                       "min_kw": minimum, "max_kw": maximum,
                       "energy_kwh": energy, "reading_count": int(count_value)}
    missing, extra = set(expected) - set(actual), set(actual) - set(expected)
    mismatches = []
    largest = Decimal(0)
    for key in expected.keys() & actual.keys():
        reference, observed = expected[key], actual[key]
        if reference["window_end_ms"] != observed["window_end_ms"] or reference["reading_count"] != observed["reading_count"]:
            mismatches.append({"key": key, "reason": "window_end_or_reading_count"})
        for field in ("avg_kw", "min_kw", "max_kw", "energy_kwh"):
            ref_value = Decimal(reference[field])
            difference = abs(ref_value - Decimal(observed[field]))
            largest = max(largest, difference)
            if difference > max(Decimal("0.000001"), abs(ref_value) * Decimal("0.000000001")):
                mismatches.append({"key": key, "field": field, "difference": str(difference)})
    result = {"run_id": run_id, "expected_windows": len(expected), "observed_windows": len(actual),
              "missing_windows": len(missing), "extra_windows": len(extra),
              "mismatch_count": len(mismatches), "mismatches": mismatches[:10],
              "max_absolute_error": str(largest), "pass": not (missing or extra or mismatches)}
    resource_file = ROOT / "artifacts/week06" / f"{run_id}.resources.jsonl"
    if resource_file.exists():
        samples = [json.loads(line) for line in resource_file.read_text(encoding="utf-8").splitlines()]
        if samples:
            result["resource_samples"] = len(samples)
            result["container_memory_peak_mib"] = round(max(sum(c["memory_bytes"] for c in s["containers"]) for s in samples) / 1024**2, 1)
            result["container_cpu_percent_peak_sum"] = round(max(sum(c["cpu_percent"] for c in s["containers"]) for s in samples), 1)
    destination = ROOT / "artifacts/week07"
    destination.mkdir(parents=True, exist_ok=True)
    (destination / f"{run_id}.verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["pass"]:
        raise AssertionError("RisingWave does not match the offline reference")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--timeout", type=int, default=120)
    arguments = parser.parse_args()
    verify(arguments.run_id, arguments.timeout)
