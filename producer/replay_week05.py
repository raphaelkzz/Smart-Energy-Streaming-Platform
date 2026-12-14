"""Send a prepared week-5 schedule to the isolated v2 Kafka topic."""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from confluent_kafka import Producer

TOPIC = "energy.meter.raw.v2"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule", type=Path, required=True)
    parser.add_argument("--broker", default="redpanda:9092")
    parser.add_argument("--rate", type=float, default=100)
    return parser.parse_args()


def iter_messages(path):
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            message = json.loads(line)
            if message["partition"] != 0 or message["delivery_seq"] != line_number - 1:
                raise ValueError(f"Invalid schedule order at line {line_number}")
            event = message["event"]
            yield {**event, "run_id": message["run_id"], "delivery_seq": message["delivery_seq"]}


def main():
    args = parse_args()
    if args.rate < 0:
        raise ValueError("Rate must not be negative")
    producer = Producer({"bootstrap.servers": args.broker, "enable.idempotence": True,
                         "acks": "all", "compression.type": "gzip"})
    failures = []

    def delivery(error, _message):
        if error:
            failures.append(str(error))

    sent = 0
    began = time.monotonic()
    for event in iter_messages(args.schedule):
        event["produced_at_ms"] = int(datetime.now(timezone.utc).timestamp() * 1000)
        payload = json.dumps(event, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        while True:
            try:
                producer.produce(TOPIC, key=event["meter_id"].encode(), value=payload, partition=0, on_delivery=delivery)
                break
            except BufferError:
                producer.poll(1)
        sent += 1
        producer.poll(0)
        if args.rate:
            delay = began + sent / args.rate - time.monotonic()
            if delay > 0:
                time.sleep(delay)
    remaining = producer.flush(60)
    if failures or remaining:
        raise RuntimeError(f"Broker delivery failed: {len(failures)} errors, {remaining} unconfirmed")
    print(json.dumps({"topic": TOPIC, "messages_confirmed": sent,
                      "elapsed_seconds": round(time.monotonic() - began, 3)}))


if __name__ == "__main__":
    main()
