#!/usr/bin/env python3
"""
Fetch CSV snapshots from a URL every X minutes and save them with timestamps.

Example:
    python fetch_snapshots.py \
        --url "https://opendata.bruxelles.be/api/explore/v2.1/catalog/datasets/disponibilite-en-temps-reel-des-velos-villo-rbc/exports/csv" \
        --output-dir ./villo_data \
        --interval 5

Timestamp format used in filenames:
    YYYYMMDD_HHMMSS
Example filename:
    snapshot_20260414_153000.csv
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from zoneinfo import ZoneInfo


DEFAULT_TIMEZONE = "Europe/Brussels"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Periodically fetch a CSV and save timestamped snapshots."
    )
    parser.add_argument(
        "--url",
        required=True,
        help="Direct URL to the CSV export.",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Directory where timestamped CSV snapshots will be saved.",
    )
    parser.add_argument(
        "--interval",
        type=float,
        required=True,
        help="Polling interval in minutes.",
    )
    parser.add_argument(
        "--prefix",
        default="snapshot",
        help="Filename prefix for saved files (default: snapshot).",
    )
    parser.add_argument(
        "--timezone",
        default=DEFAULT_TIMEZONE,
        help=f"IANA timezone name for timestamps (default: {DEFAULT_TIMEZONE}).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="HTTP request timeout in seconds (default: 60).",
    )
    return parser.parse_args()


def current_timestamp(tz_name: str) -> str:
    tz = ZoneInfo(tz_name)
    return datetime.now(tz).strftime("%Y%m%d_%H%M%S")


def fetch_csv(url: str, timeout: float) -> bytes:
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response.content


def save_snapshot(content: bytes, output_dir: Path, prefix: str, timestamp: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    file_path = output_dir / f"{prefix}_{timestamp}.csv"

    # Prevent accidental overwrite in the unlikely event of same-second collisions.
    counter = 1
    while file_path.exists():
        file_path = output_dir / f"{prefix}_{timestamp}_{counter}.csv"
        counter += 1

    file_path.write_bytes(content)
    return file_path


def main() -> int:
    args = parse_args()

    if args.interval <= 0:
        print("Error: --interval must be > 0.", file=sys.stderr)
        return 1

    output_dir = Path(args.output_dir)

    print(
        f"Starting fetch loop.\n"
        f"URL: {args.url}\n"
        f"Output directory: {output_dir.resolve()}\n"
        f"Interval: {args.interval} minute(s)\n"
        f"Timezone: {args.timezone}\n"
        f"Press Ctrl+C to stop."
    )

    sleep_seconds = args.interval * 60.0

    try:
        while True:
            ts = current_timestamp(args.timezone)
            try:
                content = fetch_csv(args.url, args.timeout)
                saved_to = save_snapshot(content, output_dir, args.prefix, ts)
                print(f"[{ts}] Saved: {saved_to}")
            except requests.RequestException as exc:
                print(f"[{ts}] HTTP error: {exc}", file=sys.stderr)
            except Exception as exc:
                print(f"[{ts}] Unexpected error: {exc}", file=sys.stderr)

            time.sleep(sleep_seconds)

    except KeyboardInterrupt:
        print("\nStopped by user.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())