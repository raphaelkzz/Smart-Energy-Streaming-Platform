"""Compare ClickHouse week-5 rows with the independent UCI window reference."""

import argparse
import json
import os
import re
import time
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen
from base64 import b64encode

ROOT = Path(__file__).resolve().parents[1]


def credentials():
    values = {}
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip('"').strip("'")
    return (os.getenv("CLICKHOUSE_USER", values.get("CLICKHOUSE_USER", "energy")),
            os.getenv("CLICKHOUSE_PASSWORD", values.get("CLICKHOUSE_PASSWORD", "energy_dev_password")))


def query(sql):
    user, password = credentials()
    token = b64encode(f"{user}:{password}".encode()).decode()
    request = Request("http://localhost:8123/", data=sql.encode(),
                      headers={"Authorization": f"Basic {token}"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode()


def verify(run_id, timeout):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", run_id):
        raise ValueError("Unsafe run ID")
    base = ROOT / "artifacts/week05"
    manifest = json.loads((base / f"{run_id}.manifest.json").read_text(encoding="utf-8"))
    expected = {}
    with (base / f"{run_id}.expected.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            key = (row["meter_id"], row["window_start_ms"])
            if key in expected:
                raise AssertionError(f"Duplicate reference window {key}")
            expected[key] = row
    if len(expected) != manifest["expected_windows"]:
        raise AssertionError("Reference count differs from the run manifest")
    deadline = time.monotonic() + timeout
    count_sql = ("SELECT count() FROM smart_energy.v_meter_energy_15m_week05 "
                 f"WHERE run_id = '{run_id}' FORMAT TabSeparated")
    actual_count = 0
    while True:
        actual_count = int(query(count_sql).strip())
        if actual_count >= len(expected) or time.monotonic() >= deadline:
            break
        time.sleep(2)
    data_sql = ("SELECT meter_id, toUnixTimestamp64Milli(window_start) AS window_start_ms, "
                "toUnixTimestamp64Milli(window_end) AS window_end_ms, "
                "avg_kw, min_kw, max_kw, energy_kwh, reading_count "
                "FROM smart_energy.v_meter_energy_15m_week05 "
                f"WHERE run_id = '{run_id}' FORMAT JSONEachRow")
    actual = {}
    for line in query(data_sql).splitlines():
        row = json.loads(line)
        key = (row["meter_id"], row["window_start_ms"])
        if key in actual:
            raise AssertionError(f"Duplicate ClickHouse window {key}")
        actual[key] = row
    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    mismatches = []
    max_absolute_error = Decimal(0)
    for key in expected.keys() & actual.keys():
        ref, got = expected[key], actual[key]
        if ref["window_end_ms"] != got["window_end_ms"] or ref["reading_count"] != got["reading_count"]:
            mismatches.append({"key": key, "reason": "window_end_or_count"})
        for field in ("avg_kw", "min_kw", "max_kw", "energy_kwh"):
            reference = Decimal(ref[field])
            difference = abs(reference - Decimal(str(got[field])))
            max_absolute_error = max(max_absolute_error, difference)
            if difference > max(Decimal("0.000001"), abs(reference) * Decimal("0.000000001")):
                mismatches.append({"key": key, "field": field, "difference": str(difference)})
    result = {"run_id": run_id, "expected_windows": len(expected), "observed_windows": len(actual),
              "missing_windows": len(missing), "extra_windows": len(extra),
              "mismatches": mismatches[:10], "mismatch_count": len(mismatches),
              "max_absolute_error": str(max_absolute_error),
              "pass": not (missing or extra or mismatches)}
    report_path = ROOT / "artifacts/week05" / f"{run_id}.verification.json"
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["pass"]:
        raise AssertionError("Week-5 comparison failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--timeout", type=int, default=120)
    arguments = parser.parse_args()
    verify(arguments.run_id, arguments.timeout)
