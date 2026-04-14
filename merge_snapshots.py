#!/usr/bin/env python3
"""
Merge timestamped CSV snapshots into a single CSV, adding a time column first.

Expected input filenames:
    <prefix>_YYYYMMDD_HHMMSS.csv
or
    <prefix>_YYYYMMDD_HHMMSS_<n>.csv

Examples:
    python merge_snapshots.py --input-dir ./villo_data --output merged.csv

    python merge_snapshots.py \
        --input-dir ./villo_data \
        --output merged_range.csv \
        --start 20260414_120000 \
        --end 20260414_180000
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd


TIMESTAMP_PATTERN = re.compile(r"(\d{8}_\d{6})")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Merge timestamped CSV snapshots into one CSV."
    )
    parser.add_argument(
        "--input-dir",
        required=True,
        help="Folder containing timestamped CSV snapshots.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output merged CSV file path.",
    )
    parser.add_argument(
        "--start",
        default=None,
        help="Optional inclusive start timestamp in format YYYYMMDD_HHMMSS.",
    )
    parser.add_argument(
        "--end",
        default=None,
        help="Optional inclusive end timestamp in format YYYYMMDD_HHMMSS.",
    )
    parser.add_argument(
        "--encoding",
        default="utf-8",
        help="Encoding used to read/write CSV files (default: utf-8).",
    )
    parser.add_argument(
        "--sep",
        default=",",
        help="CSV delimiter (default: ,).",
    )
    return parser.parse_args()


def parse_timestamp(ts: str) -> datetime:
    try:
        return datetime.strptime(ts, "%Y%m%d_%H%M%S")
    except ValueError as exc:
        raise ValueError(
            f"Invalid timestamp '{ts}'. Expected format: YYYYMMDD_HHMMSS"
        ) from exc


def extract_timestamp_from_filename(path: Path) -> Optional[str]:
    match = TIMESTAMP_PATTERN.search(path.stem)
    if match:
        return match.group(1)
    return None


def in_range(
    ts: datetime,
    start: Optional[datetime],
    end: Optional[datetime],
) -> bool:
    if start is not None and ts < start:
        return False
    if end is not None and ts > end:
        return False
    return True


def load_and_tag_csv(path: Path, ts_str: str, encoding: str, sep: str) -> pd.DataFrame:
    df = pd.read_csv(path, encoding=encoding, sep=sep)
    df.insert(0, "time", ts_str)
    return df


def main() -> int:
    args = parse_args()

    input_dir = Path(args.input_dir)
    output_path = Path(args.output)

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"Error: input directory does not exist: {input_dir}", file=sys.stderr)
        return 1

    start_dt = parse_timestamp(args.start) if args.start else None
    end_dt = parse_timestamp(args.end) if args.end else None

    if start_dt and end_dt and start_dt > end_dt:
        print("Error: --start must be <= --end.", file=sys.stderr)
        return 1

    csv_files = sorted(input_dir.glob("*.csv"))
    if not csv_files:
        print(f"No CSV files found in: {input_dir}", file=sys.stderr)
        return 1

    selected_frames: list[pd.DataFrame] = []
    selected_count = 0
    skipped_count = 0

    for csv_file in csv_files:
        ts_str = extract_timestamp_from_filename(csv_file)
        if ts_str is None:
            skipped_count += 1
            print(f"Skipping (no timestamp in filename): {csv_file.name}", file=sys.stderr)
            continue

        try:
            ts_dt = parse_timestamp(ts_str)
        except ValueError:
            skipped_count += 1
            print(f"Skipping (bad timestamp format): {csv_file.name}", file=sys.stderr)
            continue

        if not in_range(ts_dt, start_dt, end_dt):
            continue

        try:
            df = load_and_tag_csv(csv_file, ts_str, args.encoding, args.sep)
            selected_frames.append(df)
            selected_count += 1
        except Exception as exc:
            skipped_count += 1
            print(f"Skipping {csv_file.name}: {exc}", file=sys.stderr)

    if not selected_frames:
        print("No files matched the requested range.", file=sys.stderr)
        return 1

    merged = pd.concat(selected_frames, ignore_index=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output_path, index=False, encoding=args.encoding, sep=args.sep)

    print(
        f"Merged {selected_count} file(s) into {output_path} "
        f"({len(merged)} rows). Skipped: {skipped_count}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())