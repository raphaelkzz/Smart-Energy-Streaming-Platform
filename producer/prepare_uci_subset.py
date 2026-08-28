"""Create a reproducible long-format subset of the UCI electricity dataset."""

from __future__ import annotations

import argparse
import csv
from collections import deque
from pathlib import Path


INTERVALS_PER_DAY = 96


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="UCI LD2011_2014.txt")
    parser.add_argument("--output", required=True, help="Long-format CSV output")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--meters", type=int, default=20)
    parser.add_argument("--max-power-kw", type=float, default=8.0)
    parser.add_argument("--min-nonzero-ratio", type=float, default=0.95)
    return parser.parse_args()


def read_tail(source: Path, row_count: int) -> tuple[list[str], list[list[str]]]:
    if row_count <= 0:
        raise ValueError("row_count must be positive")
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=";")
        header = [value.strip() for value in next(reader)]
        rows = deque((row for row in reader if row), maxlen=row_count)
    if len(rows) < row_count:
        raise ValueError(f"Dataset only contains {len(rows)} data rows")
    return header, list(rows)


def select_meters(
    header: list[str],
    rows: list[list[str]],
    count: int,
    max_power_kw: float,
    min_nonzero_ratio: float,
) -> list[int]:
    if count <= 0:
        raise ValueError("count must be positive")
    candidates: list[tuple[float, int]] = []
    for index in range(1, len(header)):
        values = [float(row[index].strip().replace(",", ".")) for row in rows]
        nonzero_ratio = sum(value > 0 for value in values) / len(values)
        if nonzero_ratio >= min_nonzero_ratio and max(values) <= max_power_kw:
            candidates.append((sum(values) / len(values), index))

    candidates.sort(reverse=True)
    if len(candidates) < count:
        raise ValueError(
            f"Only {len(candidates)} meters satisfy the selection rules; requested {count}"
        )
    return [index for _, index in candidates[:count]]


def write_long_csv(
    output: Path,
    header: list[str],
    rows: list[list[str]],
    meter_indexes: list[int],
) -> int:
    output.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["meter_id", "event_time", "power_kw"])
        for row in rows:
            event_time = row[0].strip()
            for index in meter_indexes:
                power_kw = float(row[index].strip().replace(",", "."))
                writer.writerow([header[index], event_time, f"{power_kw:.6f}"])
                written += 1
    return written


def main() -> None:
    args = parse_args()
    if not 0.0 <= args.min_nonzero_ratio <= 1.0:
        raise ValueError("min-nonzero-ratio must be between 0 and 1")

    source = Path(args.source)
    output = Path(args.output)
    header, rows = read_tail(source, args.days * INTERVALS_PER_DAY)
    meter_indexes = select_meters(
        header,
        rows,
        args.meters,
        args.max_power_kw,
        args.min_nonzero_ratio,
    )
    written = write_long_csv(output, header, rows, meter_indexes)

    print(f"Source interval: {rows[0][0]} -> {rows[-1][0]}")
    print(f"Selected meters: {', '.join(header[index] for index in meter_indexes)}")
    print(f"Wrote {written:,} readings to {output}")


if __name__ == "__main__":
    main()
