#!/usr/bin/env python3
"""Build session-level strict-order and any-order eCommerce funnels."""

from __future__ import annotations

import shutil
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter


ROOT = Path(__file__).resolve().parents[1]
PARQUET = ROOT / "data/processed/cleaned_sample.parquet"
OUTPUTS = ROOT / "outputs"
FIGURES = ROOT / "figures"
MIN_BRAND_SESSIONS = 100


def sql_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def assert_valid_table(frame: pd.DataFrame, name: str) -> None:
    if frame.empty:
        raise RuntimeError(f"{name} is empty.")
    if frame.isna().any().any():
        raise RuntimeError(f"{name} contains null values.")
    if (frame["sessions"] < 0).any():
        raise RuntimeError(f"{name} has a negative session count.")


def save_chart(overall: pd.DataFrame, segments: pd.DataFrame) -> None:
    strict = overall[overall.funnel_type == "strict_order"].sort_values("stage_order")
    any_order = overall[overall.funnel_type == "any_order"].sort_values("stage_order")
    fig, ax = plt.subplots(figsize=(8, 5))
    positions = range(len(strict))
    width = 0.36
    bars_a = ax.bar([x - width / 2 for x in positions], strict.sessions, width,
                    label="Strict order", color="#2563eb")
    bars_b = ax.bar([x + width / 2 for x in positions], any_order.sessions, width,
                    label="Any order", color="#93c5fd")
    labels = ["View", "Cart stage", "Purchase stage"]
    ax.set_xticks(list(positions), labels)
    ax.set_ylabel("Sessions")
    ax.set_title("Session funnel counts: strict sequence vs any order")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.2)
    for bars in (bars_a, bars_b):
        ax.bar_label(bars, labels=[f"{int(b.get_height()):,}" for b in bars], padding=2, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURES / "funnel_overall.png", dpi=170)
    plt.close(fig)

    category = segments[(segments.segment_type == "category_main") &
                        (segments.funnel_type == "strict_order") &
                        (segments.stage_order == 3)].sort_values("conversion_from_previous")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(category.segment_value, category.sessions / category.base_sessions,
            color="#0f766e")
    ax.set_xlabel("Sessions completing strict view → cart → purchase / category sessions")
    ax.set_title("Strict-order purchase rate by top category")
    ax.xaxis.set_major_formatter(PercentFormatter(1.0))
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    fig.savefig(FIGURES / "funnel_category_strict_rate.png", dpi=170)
    plt.close(fig)


def main() -> None:
    if not PARQUET.is_file():
        raise SystemExit("Cleaned sample missing. Run scripts/run_cleaning.py first.")
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    temp_dir = ROOT / "data/processed/duckdb_tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    sql = (ROOT / "sql/02_funnel.sql").read_text(encoding="utf-8")
    sql = sql.replace("__PARQUET_PATH__", sql_quote(str(PARQUET.resolve())))
    sql = sql.replace("__MIN_BRAND_SESSIONS__", str(MIN_BRAND_SESSIONS))
    con = duckdb.connect(database=":memory:")
    try:
        con.execute("SET memory_limit='3GB'")
        con.execute(f"SET temp_directory={sql_quote(str(temp_dir.resolve()))}")
        con.execute("SET max_temp_directory_size='2GB'")
        con.execute(sql)

        overall = con.execute(
            "SELECT * FROM funnel_results WHERE segment_type='overall' "
            "ORDER BY funnel_type, stage_order"
        ).fetchdf()
        segments = con.execute(
            "SELECT * FROM funnel_results WHERE segment_type<>'overall' "
            "ORDER BY segment_type, segment_value, funnel_type, stage_order"
        ).fetchdf()
        no_view = con.execute("SELECT * FROM purchase_sessions_without_view").fetchdf()
        quartiles = con.execute("SELECT * FROM price_quartile_bounds").fetchdf()
        session_count = int(con.execute("SELECT count(*) FROM session_facts").fetchone()[0])
        category_counts = con.execute("SELECT * FROM top_categories ORDER BY session_count DESC, category_main").fetchdf()
        brand_counts = con.execute("SELECT * FROM top_brands ORDER BY session_count DESC, brand").fetchdf()

        assert_valid_table(overall, "overall funnel")
        assert_valid_table(segments, "segmented funnel")
        if no_view.empty or no_view.isna().any().any() or quartiles.isna().any().any():
            raise RuntimeError("Purchase-without-view summary or price quartiles are invalid.")
        strict_purchase = overall[overall.funnel_type == "strict_order"].sort_values("stage_order")
        strict_counts = strict_purchase.sessions.tolist()
        if len(strict_counts) != 3 or not (strict_counts[0] >= strict_counts[1] >= strict_counts[2]):
            raise RuntimeError(f"Strict funnel counts are not monotonic: {strict_counts}")
        for (segment_type, segment_value), group in segments[
            segments.funnel_type == "strict_order"
        ].groupby(["segment_type", "segment_value"]):
            counts = group.sort_values("stage_order").sessions.tolist()
            if len(counts) != 3 or not (counts[0] >= counts[1] >= counts[2]):
                raise RuntimeError(
                    f"Strict funnel is not monotonic for {segment_type}={segment_value}: {counts}"
                )
        if int(overall.base_sessions.iloc[0]) != session_count:
            raise RuntimeError("Overall funnel base does not match session fact count.")

        overall.to_csv(OUTPUTS / "funnel_overall.csv", index=False)
        segments.to_csv(OUTPUTS / "funnel_segments.csv", index=False)
        no_view.to_csv(OUTPUTS / "purchase_sessions_without_view.csv", index=False)
        quartiles.to_csv(OUTPUTS / "price_quartile_bounds.csv", index=False)
        category_counts.to_csv(OUTPUTS / "funnel_top_categories.csv", index=False)
        brand_counts.to_csv(OUTPUTS / "funnel_top_brands.csv", index=False)

        kpis = pd.DataFrame([
            {"kpi": "total_sessions", "value": session_count},
            {"kpi": "strict_view_sessions", "value": int(strict_counts[0])},
            {"kpi": "strict_cart_sessions", "value": int(strict_counts[1])},
            {"kpi": "strict_purchase_sessions", "value": int(strict_counts[2])},
            {"kpi": "purchase_sessions_without_view", "value": int(no_view.iloc[0].purchase_sessions_without_view)},
            {"kpi": "purchase_sessions_without_view_share", "value": float(no_view.iloc[0].share_of_purchase_sessions_without_view)},
        ])
        if kpis.value.isna().any():
            raise RuntimeError("Funnel KPI table has null values.")
        kpis.to_csv(OUTPUTS / "funnel_kpis.csv", index=False)

        save_chart(overall, segments)
        chart_paths = [FIGURES / "funnel_overall.png", FIGURES / "funnel_category_strict_rate.png"]
        if any(not path.is_file() or path.stat().st_size <= 5 * 1024 for path in chart_paths):
            raise RuntimeError("A funnel figure is missing or smaller than 5 KB.")
        for filename in ["funnel_overall.csv", "funnel_segments.csv", "purchase_sessions_without_view.csv",
                         "price_quartile_bounds.csv", "funnel_top_categories.csv", "funnel_top_brands.csv", "funnel_kpis.csv"]:
            path = OUTPUTS / filename
            if not path.is_file() or path.stat().st_size == 0 or path.stat().st_size >= 5 * 1024 * 1024:
                raise RuntimeError(f"Aggregated output {filename} is missing, empty, or too large.")

        print(f"Sessions: {session_count:,}")
        print(overall[["funnel_type", "stage", "sessions", "conversion_from_previous", "dropoff_from_previous"]].to_string(index=False))
        print(no_view.to_string(index=False))
        print(f"Segments: {len(segments):,} rows; figures: {', '.join(p.name for p in chart_paths)}")
    finally:
        con.close()
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
