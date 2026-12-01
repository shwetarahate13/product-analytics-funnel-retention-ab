#!/usr/bin/env python3
"""Clean a user-level sample of REES46 events with DuckDB."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUTS = [ROOT / "data/raw/2019-Oct.csv", ROOT / "data/raw/2019-Nov.csv"]
SOURCE_COLUMNS = (
    "event_time, event_type, product_id, category_id, category_code, "
    "brand, price, user_id, user_session"
)


def quote_sql(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def build_source_relation(paths: list[Path]) -> str:
    branches = []
    for path in paths:
        resolved = path.resolve()
        branches.append(
            f"SELECT {SOURCE_COLUMNS}, {quote_sql(path.name)} AS source_file "
            f"FROM read_csv({quote_sql(str(resolved))}, header=true, all_varchar=true)"
        )
    return "\nUNION ALL\n".join(branches)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--inputs",
        nargs="+",
        type=Path,
        default=DEFAULT_INPUTS,
        help="REES46 CSV files; missing default month files are skipped.",
    )
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    parser.add_argument("--processed-dir", type=Path, default=ROOT / "data/processed")
    args = parser.parse_args()

    inputs = [path for path in args.inputs if path.is_file()]
    if not inputs:
        missing = ", ".join(str(path) for path in args.inputs)
        raise SystemExit(f"No input CSV found. Expected: {missing}")
    if any(path.stat().st_size == 0 for path in inputs):
        raise SystemExit("An input CSV is empty; refusing to run.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    args.processed_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = args.processed_dir / "duckdb_tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    sql_text = (ROOT / "sql/01_clean.sql").read_text(encoding="utf-8")
    sql_text = sql_text.replace("__SOURCE_RELATION__", build_source_relation(inputs))

    con = duckdb.connect(database=":memory:")
    con.execute("SET memory_limit='4GB'")
    con.execute(f"SET temp_directory={quote_sql(str(temp_dir.resolve()))}")
    con.execute(sql_text)

    parquet_path = args.processed_dir / "cleaned_sample.parquet"
    con.execute(
        f"COPY cleaned_events TO {quote_sql(str(parquet_path.resolve()))} "
        "(FORMAT PARQUET, COMPRESSION ZSTD)"
    )
    log = con.execute(
        "SELECT metric, row_count FROM cleaning_log ORDER BY "
        "CASE WHEN metric LIKE 'sampled_rows_%' THEN 2 ELSE 1 END, metric"
    ).fetchdf()
    if log.empty or log["row_count"].isna().any():
        raise RuntimeError("Cleaning log is empty or contains null counts.")
    if int(log.loc[log.metric == "cleaned_rows", "row_count"].iloc[0]) == 0:
        raise RuntimeError("Cleaning produced no rows; inspect the input schema and sample.")

    log_path = args.output_dir / "cleaning_log.csv"
    log.to_csv(log_path, index=False)
    if not parquet_path.is_file() or parquet_path.stat().st_size == 0:
        raise RuntimeError("Cleaned Parquet output is missing or empty.")

    print(f"Input months: {', '.join(path.name for path in inputs)}")
    print(f"Cleaned sample: {parquet_path.stat().st_size:,} bytes")
    print(f"Cleaning log: {log_path}")
    print(log.to_string(index=False))
    con.close()
    # Spill files are not useful across runs and can consume disk space.
    shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
