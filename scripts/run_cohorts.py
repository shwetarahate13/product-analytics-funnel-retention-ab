#!/usr/bin/env python3
"""Calculate weekly activity and purchase retention by first-event week."""

from __future__ import annotations

import shutil
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


ROOT = Path(__file__).resolve().parents[1]
PARQUET = ROOT / "data/processed/cleaned_sample.parquet"
OUTPUTS = ROOT / "outputs"
FIGURES = ROOT / "figures"


def sql_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def main() -> None:
    if not PARQUET.is_file():
        raise SystemExit("Cleaned sample missing. Run scripts/run_cleaning.py first.")
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    temp_dir = ROOT / "data/processed/duckdb_tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    sql = (ROOT / "sql/03_cohorts.sql").read_text(encoding="utf-8")
    sql = sql.replace("__PARQUET_PATH__", sql_quote(str(PARQUET.resolve())))
    con = duckdb.connect(database=":memory:")
    try:
        con.execute("SET memory_limit='3GB'")
        con.execute(f"SET temp_directory={sql_quote(str(temp_dir.resolve()))}")
        con.execute("SET max_temp_directory_size='2GB'")
        con.execute(sql)
        cohort = con.execute("SELECT * FROM cohort_retention ORDER BY cohort_week, week_number").fetchdf()
        headline = con.execute("SELECT * FROM cohort_headline ORDER BY week_number").fetchdf()
        summary = con.execute("SELECT metric, value FROM cohort_summary ORDER BY metric").fetchdf()
        if cohort.empty or headline.empty or summary.empty:
            raise RuntimeError("Cohort output is empty.")
        if cohort.isna().any().any() or headline.isna().any().any() or summary.isna().any().any():
            raise RuntimeError("Cohort key tables contain null values.")
        if ((cohort.active_users > cohort.cohort_size) |
            (cohort.purchasing_users > cohort.active_users)).any():
            raise RuntimeError("Cohort counts exceed the cohort size or activity count.")
        week_zero = cohort[cohort.week_number == 0]
        if not (week_zero.active_users == week_zero.cohort_size).all():
            raise RuntimeError("Week 0 activity must include every user in the cohort.")
        if (cohort.week_number < 0).any():
            raise RuntimeError("Negative cohort age found.")
        cohort["cohort_week"] = pd.to_datetime(cohort["cohort_week"]).dt.strftime("%Y-%m-%d")

        activity = cohort[['cohort_week','week_number','cohort_size','active_users','activity_retention']].rename(
            columns={'activity_retention':'retention_rate'})
        purchase = cohort[['cohort_week','week_number','cohort_size','purchasing_users','purchase_retention']].rename(
            columns={'purchasing_users':'active_purchasing_users','purchase_retention':'retention_rate'})
        activity.to_csv(OUTPUTS / "cohort_activity_retention.csv", index=False)
        purchase.to_csv(OUTPUTS / "cohort_purchase_retention.csv", index=False)
        headline.to_csv(OUTPUTS / "cohort_headline.csv", index=False)
        summary.to_csv(OUTPUTS / "cohort_summary.csv", index=False)

        matrix = activity.pivot(index='cohort_week', columns='week_number', values='retention_rate')
        matrix = matrix.sort_index().reindex(sorted(matrix.columns), axis=1)
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.heatmap(matrix, mask=matrix.isna(), annot=True, fmt='.0%', cmap='Blues',
                    vmin=0, vmax=1, linewidths=0.5, linecolor='white',
                    cbar_kws={'label':'Weekly activity retention'}, ax=ax)
        ax.set_title('Weekly cohort activity retention (complete calendar weeks)')
        ax.set_xlabel('Weeks since first-event cohort week')
        ax.set_ylabel('First-event cohort week')
        fig.tight_layout()
        fig.savefig(FIGURES / "cohort_retention_heatmap.png", dpi=170)
        plt.close(fig)

        paths=[OUTPUTS/'cohort_activity_retention.csv', OUTPUTS/'cohort_purchase_retention.csv',
               OUTPUTS/'cohort_headline.csv', OUTPUTS/'cohort_summary.csv']
        if any(not p.is_file() or p.stat().st_size == 0 or p.stat().st_size >= 5*1024*1024 for p in paths):
            raise RuntimeError("A cohort aggregate output is missing, empty, or over 5 MB.")
        chart=FIGURES/'cohort_retention_heatmap.png'
        if not chart.is_file() or chart.stat().st_size <= 5*1024:
            raise RuntimeError("Cohort heatmap is missing or smaller than 5 KB.")
        print(summary.to_string(index=False))
        print(headline.to_string(index=False))
        print(f"Cohort rows: {len(cohort)}; heatmap: {chart.stat().st_size:,} bytes")
    finally:
        con.close()
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
