"""Replay smart-meter readings to Redpanda/Kafka."""

from __future__ import annotations

import argparse
import json
import logging
import random
import time
from datetime import datetime, timezone

from confluent_kafka import Producer

from core import FaultConfig, inject_faults, iter_readings, to_event


LOGGER = logging.getLogger("smart-energy-producer")
TOPIC = "energy.meter.raw.v1"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="CSV or UCI TXT file")
    parser.add_argument("--broker", default="localhost:19092")
    parser.add_argument("--rate", type=float, default=250.0, help="events/second; 0 is unlimited")
    parser.add_argument("--duplicate-rate", type=float, default=0.0)
    parser.add_argument("--late-rate", type=float, default=0.0)
    parser.add_argument("--invalid-rate", type=float, default=0.0)
    parser.add_argument("--anomaly-rate", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=22133031)
    parser.add_argument("--limit", type=int, default=0, help="0 sends all events")
    return parser.parse_args()


def wait_for_broker(producer: Producer, retries: int = 30) -> None:
    for attempt in range(1, retries + 1):
        try:
            producer.list_topics(timeout=3)
            return
        except Exception as exc:  # confluent-kafka raises implementation-specific errors
            if attempt == retries:
                raise RuntimeError("Kafka broker is not ready") from exc
            LOGGER.info("Waiting for broker (%d/%d)", attempt, retries)
            time.sleep(2)


def main() -> None:
    args = parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    faults = FaultConfig(
        duplicate_rate=args.duplicate_rate,
        late_rate=args.late_rate,
        invalid_rate=args.invalid_rate,
        anomaly_rate=args.anomaly_rate,
    )
    rng = random.Random(args.seed)
    producer = Producer(
        {
            "bootstrap.servers": args.broker,
            "client.id": "smart-energy-replay",
            "enable.idempotence": True,
            "acks": "all",
            "compression.type": "gzip",
        }
    )
    wait_for_broker(producer)

    sent = 0
    duplicates = 0
    started = time.monotonic()
    interval = 1.0 / args.rate if args.rate > 0 else 0.0

    for reading in iter_readings(args.source):
        modified, duplicate, flags = inject_faults(reading, faults, rng)
        event = to_event(modified, datetime.now(timezone.utc), flags)
        payload = json.dumps(event, separators=(",", ":"), ensure_ascii=False)
        key = modified.meter_id.encode("utf-8")

        producer.produce(TOPIC, key=key, value=payload.encode("utf-8"))
        sent += 1
        if duplicate:
            producer.produce(TOPIC, key=key, value=payload.encode("utf-8"))
            sent += 1
            duplicates += 1

        producer.poll(0)
        if sent % 1000 == 0:
            LOGGER.info("Sent %s events", f"{sent:,}")
        if args.limit and sent >= args.limit:
            break
        if interval:
            target = started + sent * interval
            delay = target - time.monotonic()
            if delay > 0:
                time.sleep(delay)

    producer.flush(30)
    elapsed = max(time.monotonic() - started, 0.001)
    LOGGER.info(
        "Replay complete: sent=%d duplicates=%d elapsed=%.2fs rate=%.1f events/s",
        sent,
        duplicates,
        elapsed,
        sent / elapsed,
    )


if __name__ == "__main__":
    main()
