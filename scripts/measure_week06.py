"""Sample container resources and measure replay-to-ClickHouse visibility latency."""

import argparse
import json
import math
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from verify_week05 import ROOT, query

OUTPUT = ROOT / "artifacts/week06"
SERVICES = ("redpanda", "jobmanager", "taskmanager", "clickhouse")


def run_command(*arguments):
    result = subprocess.run(arguments, cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8")
    return result.stdout


def memory_bytes(value):
    first = value.split(" / ", 1)[0].strip()
    match = re.fullmatch(r"([0-9.]+)(B|KiB|MiB|GiB|TiB|kB|MB|GB)", first)
    if not match:
        raise ValueError(f"Unexpected Docker memory value: {value}")
    scale = {"B": 1, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3,
             "TiB": 1024**4, "kB": 1000, "MB": 1000**2, "GB": 1000**3}
    return round(float(match.group(1)) * scale[match.group(2)])


def sample(run_id, duration, interval, services=SERVICES):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    ids = run_command("docker", "compose", "ps", "-q", *services).splitlines()
    if len(ids) != len(services):
        raise RuntimeError(f"Expected {len(services)} running services, found {len(ids)}")
    destination = OUTPUT / f"{run_id}.resources.jsonl"
    deadline = time.monotonic() + duration
    with destination.open("w", encoding="utf-8") as handle:
        while time.monotonic() < deadline:
            output = run_command("docker", "stats", "--no-stream", "--format", "{{json .}}", *ids)
            containers = [json.loads(line) for line in output.splitlines() if line.strip()]
            row = {"sampled_at": datetime.now(timezone.utc).isoformat(),
                   "containers": [{"name": item["Name"], "cpu_percent": float(item["CPUPerc"].strip("%")),
                                   "memory_bytes": memory_bytes(item["MemUsage"])} for item in containers]}
            handle.write(json.dumps(row) + "\n")
            handle.flush()
            time.sleep(interval)
    print(json.dumps({"run_id": run_id, "resource_samples": sum(1 for _ in destination.open(encoding="utf-8")),
                      "file": str(destination.relative_to(ROOT))}))


def percentile(values, p):
    return values[max(0, math.ceil(len(values) * p) - 1)]


def analyze(run_id, offset, messages):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", run_id):
        raise ValueError("Unsafe run ID")
    manifest = json.loads((ROOT / "artifacts/week05" / f"{run_id}.manifest.json").read_text(encoding="utf-8"))
    if messages != manifest["messages"]:
        raise ValueError("Message count does not match manifest")
    raw = run_command("docker", "compose", "exec", "-T", "redpanda", "rpk", "-X",
                      "brokers=redpanda:9092", "topic", "consume", "energy.meter.raw.v2",
                      "-o", f"{offset}:{offset + messages}", "-f", "%v\\n")
    produced = {}
    seen = 0
    for line in raw.splitlines():
        event = json.loads(line)
        if event.get("run_id") != run_id:
            raise AssertionError("Raw topic offset range contains another run")
        seen += 1
        if event["record_kind"] == "measurement":
            key = (event["meter_id"], event["event_time_ms"])
            if key in produced:
                raise AssertionError(f"Duplicate raw reading: {key}")
            produced[key] = event["produced_at_ms"]
    if seen != messages or len(produced) != manifest["expected_windows"]:
        raise AssertionError(f"Raw topic count mismatch: {seen}, {len(produced)}")
    sql = ("SELECT meter_id, toUnixTimestamp64Milli(window_start) AS window_start_ms, "
           "toUnixTimestamp64Milli(stored_at) AS stored_at_ms "
           "FROM smart_energy.v_meter_energy_15m_week05 "
           f"WHERE run_id = '{run_id}' FORMAT JSONEachRow")
    rows = [json.loads(line) for line in query(sql).splitlines()]
    if len(rows) != manifest["expected_windows"]:
        raise AssertionError(f"ClickHouse has {len(rows)} of {manifest['expected_windows']} windows")
    lags = []
    for row in rows:
        key = (row["meter_id"], row["window_start_ms"])
        if key not in produced:
            raise AssertionError(f"ClickHouse key missing from raw input: {key}")
        lags.append(row["stored_at_ms"] - produced[key])
    lags.sort()
    if lags[0] < 0:
        raise AssertionError("Negative latency indicates clock disagreement or a bad join")
    resource_file = OUTPUT / f"{run_id}.resources.jsonl"
    samples = [json.loads(line) for line in resource_file.read_text(encoding="utf-8").splitlines()]
    memory = [sum(c["memory_bytes"] for c in sample["containers"]) for sample in samples]
    cpu = [sum(c["cpu_percent"] for c in sample["containers"]) for sample in samples]
    result = {"run_id": run_id, "messages": messages, "windows": len(lags),
              "latency_definition": "producer produced_at_ms to ClickHouse stored_at, includes watermark wait and sink ingestion",
              "latency_ms": {"min": lags[0], "p50": percentile(lags, .50),
                             "p95": percentile(lags, .95), "p99": percentile(lags, .99), "max": lags[-1]},
              "resource_scope": "Four project containers only; excludes Docker Desktop/WSL host overhead",
              "resource_samples": len(samples), "container_memory_peak_mib": round(max(memory) / 1024**2, 1),
              "container_cpu_percent_peak_sum": round(max(cpu), 1)}
    destination = OUTPUT / f"{run_id}.metrics.json"
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sampling = commands.add_parser("sample")
    sampling.add_argument("--run-id", required=True)
    sampling.add_argument("--duration", type=int, default=30)
    sampling.add_argument("--interval", type=float, default=2)
    sampling.add_argument("--services", default=",".join(SERVICES))
    analysis = commands.add_parser("analyze")
    analysis.add_argument("--run-id", required=True)
    analysis.add_argument("--raw-offset", type=int, required=True)
    analysis.add_argument("--messages", type=int, required=True)
    args = parser.parse_args()
    if args.command == "sample":
        sample(args.run_id, args.duration, args.interval, tuple(args.services.split(",")))
    else:
        analyze(args.run_id, args.raw_offset, args.messages)
