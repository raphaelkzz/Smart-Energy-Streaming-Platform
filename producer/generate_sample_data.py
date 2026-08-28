"""Generate deterministic 15-minute smart-meter data for the local demo."""

from __future__ import annotations

import csv
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path


def main() -> None:
    output = Path(__file__).resolve().parents[1] / "data" / "sample_meter_readings.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(22133031)
    start = datetime(2026, 8, 24, tzinfo=timezone.utc)
    meters = [f"MT_{number:03d}" for number in range(1, 9)]

    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["meter_id", "event_time", "power_kw"])
        for step in range(2 * 24 * 4):
            timestamp = start + timedelta(minutes=15 * step)
            hour = timestamp.hour + timestamp.minute / 60.0
            daily_curve = 1.4 + 0.8 * math.sin((hour - 7) * math.pi / 12) ** 2
            evening_peak = 2.0 * math.exp(-((hour - 19.0) ** 2) / 4.0)
            for index, meter_id in enumerate(meters, start=1):
                power = daily_curve + evening_peak + index * 0.12 + rng.uniform(-0.15, 0.15)
                writer.writerow([meter_id, timestamp.isoformat(), f"{max(power, 0.05):.4f}"])

    print(f"Generated {output}")


if __name__ == "__main__":
    main()
