# Data Fetcher

Small CLI utilities for collecting timestamped CSV snapshots from a URL and merging them into a single analysis-ready CSV.

## What This Project Does

The project contains two scripts:

- `fetch_snapshots.py`: downloads a CSV from a direct URL on a fixed interval and saves each response as a timestamped file.
- `merge_snapshots.py`: reads those snapshot files, extracts the timestamp from each filename, adds it as a leading `time` column, and concatenates everything into one CSV.

## Requirements

- Python 3.9+
- Packages listed in `requirements.txt`

Install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Files

### `fetch_snapshots.py`

Fetches a CSV export repeatedly and stores each response in an output directory.

Arguments:

- `--url`: direct CSV URL to fetch
- `--output-dir`: folder where snapshots will be written
- `--interval`: polling interval in minutes
- `--prefix`: optional filename prefix, default `snapshot`
- `--timezone`: IANA timezone for timestamps, default `Europe/Brussels`
- `--timeout`: HTTP timeout in seconds, default `60`

Example:

```bash
python3 fetch_snapshots.py \
  --url "https://opendata.bruxelles.be/api/explore/v2.1/catalog/datasets/disponibilite-en-temps-reel-des-velos-villo-rbc/exports/csv" \
  --output-dir ./villo_data \
  --interval 5
```

Output filenames use this format:

```text
<prefix>_YYYYMMDD_HHMMSS.csv
<prefix>_YYYYMMDD_HHMMSS_<n>.csv
```

Example:

```text
snapshot_20260414_153000.csv
snapshot_20260414_153000_1.csv
```

If two files would land in the same second, the script appends `_1`, `_2`, and so on to avoid overwriting an earlier snapshot.

Stop the fetch loop with `Ctrl+C`.

### `merge_snapshots.py`

Merges snapshot CSV files from a directory into a single CSV.

Behavior:

- scans all `*.csv` files in the input directory
- extracts a timestamp from each filename
- optionally filters files with inclusive `--start` and `--end` timestamps
- inserts a `time` column as the first column in each dataframe
- concatenates all matching files and writes one merged CSV

Arguments:

- `--input-dir`: directory containing snapshot files
- `--output`: path of the merged CSV to create
- `--start`: optional inclusive lower bound in `YYYYMMDD_HHMMSS`
- `--end`: optional inclusive upper bound in `YYYYMMDD_HHMMSS`
- `--encoding`: CSV encoding, default `utf-8`
- `--sep`: CSV delimiter, default `,`

Merge everything:

```bash
python3 merge_snapshots.py \
  --input-dir ./villo_data \
  --output ./merged.csv
```

Merge only a time range:

```bash
python3 merge_snapshots.py \
  --input-dir ./villo_data \
  --output ./merged_range.csv \
  --start 20260414_120000 \
  --end 20260414_180000
```

Files without a parseable timestamp in the filename are skipped.

## Typical Workflow

1. Run `fetch_snapshots.py` to collect snapshots over time.
2. Stop it when you have enough data.
3. Run `merge_snapshots.py` to produce one combined CSV for analysis.

## Notes

- `fetch_snapshots.py` requires the URL to point directly to CSV content.
- The merged `time` column is stored as the filename timestamp string, for example `20260414_153000`.
- The scripts do not currently include automated tests.
