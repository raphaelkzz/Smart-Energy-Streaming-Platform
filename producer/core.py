"""Pure data functions for the smart-meter replay producer."""

from __future__ import annotations

import csv
import hashlib
import random
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Iterator


@dataclass(frozen=True)
class Reading:
    meter_id: str
    event_time: datetime
    power_kw: float


@dataclass(frozen=True)
class FaultConfig:
    duplicate_rate: float = 0.0
    late_rate: float = 0.0
    invalid_rate: float = 0.0
    anomaly_rate: float = 0.0

    def __post_init__(self) -> None:
        for name, value in vars(self).items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between 0 and 1")


def parse_datetime(value: str) -> datetime:
    """Parse ISO or UCI timestamps and normalize them to UTC."""
    cleaned = value.strip()
    parsed: datetime
    try:
        parsed = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    except ValueError:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d %H:%M:%S")

    if parsed.tzinfo is None:
        # The UCI dataset uses Portuguese local time. The prototype keeps a
        # deterministic UTC interpretation and records the limitation in docs.
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def deterministic_event_id(reading: Reading) -> str:
    material = (
        f"{reading.meter_id}|{reading.event_time.isoformat()}|1".encode("utf-8")
    )
    return hashlib.sha256(material).hexdigest()


def validate_reading(reading: Reading) -> list[str]:
    errors: list[str] = []
    if not reading.meter_id.strip():
        errors.append("missing_meter_id")
    if reading.event_time.tzinfo is None:
        errors.append("event_time_without_timezone")
    if reading.power_kw < 0:
        errors.append("negative_power_kw")
    if reading.power_kw > 1000:
        errors.append("power_kw_out_of_range")
    return errors


def energy_kwh(power_kw: float, minutes: int = 15) -> float:
    if minutes <= 0:
        raise ValueError("minutes must be positive")
    return power_kw * minutes / 60.0


def iter_readings(path: str | Path) -> Iterator[Reading]:
    """Read long-format CSV or the original UCI wide-format text file."""
    source = Path(path)
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
        reader = csv.reader(handle, delimiter=delimiter)
        header = next(reader)
        normalized = [column.strip().lower() for column in header]

        if {"meter_id", "event_time", "power_kw"}.issubset(normalized):
            index = {name: normalized.index(name) for name in normalized}
            for row in reader:
                if not row:
                    continue
                yield Reading(
                    meter_id=row[index["meter_id"]].strip(),
                    event_time=parse_datetime(row[index["event_time"]]),
                    power_kw=float(row[index["power_kw"]].replace(",", ".")),
                )
            return

        # UCI shape: first column is timestamp; remaining columns are meters.
        meter_ids = [column.strip() for column in header[1:]]
        for row in reader:
            if not row:
                continue
            timestamp = parse_datetime(row[0])
            for meter_id, raw_value in zip(meter_ids, row[1:]):
                value = raw_value.strip()
                if not value:
                    continue
                yield Reading(
                    meter_id=meter_id,
                    event_time=timestamp,
                    power_kw=float(value.replace(",", ".")),
                )


def inject_faults(
    reading: Reading,
    config: FaultConfig,
    rng: random.Random,
) -> tuple[Reading, bool, list[str]]:
    """Return a possibly modified reading, duplicate flag, and injected flags."""
    result = reading
    flags: list[str] = []

    if rng.random() < config.late_rate:
        result = replace(result, event_time=result.event_time - timedelta(minutes=10))
        flags.append("injected_late")

    if rng.random() < config.invalid_rate:
        result = replace(result, power_kw=-abs(result.power_kw) - 0.1)
        flags.append("injected_invalid")

    if rng.random() < config.anomaly_rate:
        result = replace(result, power_kw=max(60.0, result.power_kw * 5.0))
        flags.append("injected_anomaly")

    duplicate = rng.random() < config.duplicate_rate
    if duplicate:
        flags.append("injected_duplicate")
    return result, duplicate, flags


def to_event(reading: Reading, produced_at: datetime, flags: Iterable[str]) -> dict:
    return {
        "event_id": deterministic_event_id(reading),
        "meter_id": reading.meter_id,
        "event_time_ms": int(reading.event_time.timestamp() * 1000),
        "produced_at_ms": int(produced_at.timestamp() * 1000),
        "power_kw": round(reading.power_kw, 6),
        "source": "replay",
        "schema_version": 1,
        "injection_flags": list(flags),
    }
