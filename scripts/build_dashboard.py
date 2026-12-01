#!/usr/bin/env python3
"""Export aggregate dashboard tables and build a self-contained Plotly page."""

from __future__ import annotations

from pathlib import Path
import re

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
FIGURES = ROOT / "figures"
DASHBOARD = ROOT / "dashboard"


def read(name: str) -> pd.DataFrame:
    path = OUTPUTS / name
    if not path.is_file() or path.stat().st_size == 0:
        raise SystemExit(f"Required output missing: {path}")
    return pd.read_csv(path)


def main() -> None:
    DASHBOARD.mkdir(parents=True, exist_ok=True)
    overall = read("funnel_overall.csv")
    segments = read("funnel_segments.csv")
    no_view = read("purchase_sessions_without_view.csv").iloc[0]
    cohorts_activity = read("cohort_activity_retention.csv")
    cohorts_purchase = read("cohort_purchase_retention.csv")
    cohort_headline = read("cohort_headline.csv")
    group_metrics = read("ab_test_group_metrics.csv")
    ab_results = read("ab_test_results.csv")
    srm = read("ab_test_srm.csv").iloc[0]
    recommendation = read("ab_test_recommendation.csv").iloc[0]

    strict = overall[overall.funnel_type == "strict_order"].sort_values("stage_order")
    any_order = overall[overall.funnel_type == "any_order"].sort_values("stage_order")
    if len(strict) != 3 or len(any_order) != 3:
        raise RuntimeError("Funnel output must contain three stages for each definition.")
    total_sessions = int(strict.iloc[0].base_sessions)
    kpis = [
        ("eCommerce", "total_sessions", total_sessions, "sessions", "funnel_overall.csv"),
        ("eCommerce", "strict_view_to_cart_rate", float(strict.iloc[1].conversion_from_previous), "proportion", "funnel_overall.csv"),
        ("eCommerce", "strict_cart_to_purchase_rate", float(strict.iloc[2].conversion_from_previous), "proportion", "funnel_overall.csv"),
        ("eCommerce", "strict_full_path_rate", float(strict.iloc[2].sessions / total_sessions), "proportion", "funnel_overall.csv"),
        ("eCommerce", "purchase_sessions_without_view", int(no_view.purchase_sessions_without_view), "sessions", "purchase_sessions_without_view.csv"),
        ("eCommerce", "purchase_sessions_without_view_share", float(no_view.share_of_purchase_sessions_without_view), "proportion", "purchase_sessions_without_view.csv"),
    ]
    week1 = cohort_headline.loc[cohort_headline.week_number == 1].iloc[0]
    kpis.extend([
        ("eCommerce", "week1_activity_retention", float(week1.activity_retention), "proportion", "cohort_headline.csv"),
        ("eCommerce", "week1_purchase_retention", float(week1.purchase_retention), "proportion", "cohort_headline.csv"),
        ("eCommerce", "week1_eligible_users", int(week1.eligible_users), "users", "cohort_headline.csv"),
    ])
    d7 = ab_results.loc[ab_results.metric == "retention_7"].iloc[0]
    kpis.extend([
        ("Cookie Cats", "gate30_day7_retention", float(d7.rate_control), "proportion", "ab_test_results.csv"),
        ("Cookie Cats", "gate40_day7_retention", float(d7.rate_treatment), "proportion", "ab_test_results.csv"),
        ("Cookie Cats", "gate40_minus_gate30_day7_difference", float(d7.absolute_difference), "proportion", "ab_test_results.csv"),
        ("Cookie Cats", "day7_holm_adjusted_p_value", float(d7.p_value_holm_two_metrics), "p-value", "ab_test_results.csv"),
        ("Cookie Cats", "sample_ratio_mismatch_p_value", float(srm.p_value), "p-value", "ab_test_srm.csv"),
    ])
    kpi_table = pd.DataFrame(kpis, columns=["dataset", "metric", "value", "unit", "source_output"])

    funnel_table = pd.concat([overall, segments], ignore_index=True)
    cohort_table = pd.concat([
        cohorts_activity.rename(columns={"active_users": "users", "retention_rate": "retention_rate"})
        .assign(metric="activity")[['cohort_week','week_number','cohort_size','users','retention_rate','metric']],
        cohorts_purchase.rename(columns={"active_purchasing_users": "users", "retention_rate": "retention_rate"})
        .assign(metric="purchase")[['cohort_week','week_number','cohort_size','users','retention_rate','metric']],
    ], ignore_index=True)

    exports = {
        "dashboard_kpis.csv": kpi_table,
        "dashboard_funnel.csv": funnel_table,
        "dashboard_cohort.csv": cohort_table,
    }
    for name, frame in exports.items():
        if frame.empty or frame.isna().any().any():
            raise RuntimeError(f"{name} is empty or contains null values.")
        path = OUTPUTS / name
        frame.to_csv(path, index=False)
        if path.stat().st_size >= 5 * 1024 * 1024:
            raise RuntimeError(f"{name} exceeds the 5 MB aggregate-output limit.")

    category = segments[(segments.segment_type == "category_main") &
                        (segments.funnel_type == "strict_order") &
                        (segments.stage_order == 3)].copy()
    category["complete_path_rate"] = category.sessions / category.base_sessions
    category = category.sort_values("complete_path_rate")
    cohort_matrix = cohorts_activity.pivot(index="cohort_week", columns="week_number", values="retention_rate")
    cohort_matrix = cohort_matrix.sort_index().reindex(sorted(cohort_matrix.columns), axis=1)

    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=(
            "Session counts: strict and any-order", "Strict-order conversion by stage",
            "Strict completed-path rate by category", "Weekly cohort activity retention",
            "Retention by randomized gate (Wilson 95% CI)", "Gate 40 − gate 30 (bootstrap 95% CI)"
        ),
        specs=[[{"type":"xy"},{"type":"xy"}],
               [{"type":"xy"},{"type":"heatmap"}],
               [{"type":"xy"},{"type":"xy"}]],
        vertical_spacing=0.12,
        horizontal_spacing=0.12,
    )
    labels = ["View", "Cart stage", "Purchase stage"]
    fig.add_trace(go.Bar(x=labels, y=strict.sessions, name="Strict order", marker_color="#2563eb",
                         hovertemplate="%{x}<br>%{y:,} sessions<extra>Strict order</extra>"), row=1,col=1)
    fig.add_trace(go.Bar(x=labels, y=any_order.sessions, name="Any order", marker_color="#93c5fd",
                         hovertemplate="%{x}<br>%{y:,} sessions<extra>Any order</extra>"), row=1,col=1)
    fig.update_yaxes(title_text="Sessions", row=1,col=1, tickformat=",")

    conversion_labels = ["View / all sessions", "Ordered cart / view", "Ordered purchase / ordered cart"]
    conversion_values = [float(strict.iloc[0].conversion_from_previous),
                         float(strict.iloc[1].conversion_from_previous),
                         float(strict.iloc[2].conversion_from_previous)]
    fig.add_trace(go.Bar(x=conversion_labels, y=conversion_values, marker_color="#0f766e",
                         text=[f"{v:.1%}" for v in conversion_values], textposition="outside",
                         hovertemplate="%{x}<br>%{y:.2%}<extra></extra>"), row=1,col=2)
    fig.update_yaxes(title_text="Rate", tickformat=".0%", range=[0,1.08], row=1,col=2)

    fig.add_trace(go.Bar(x=category.complete_path_rate, y=category.segment_value, orientation="h",
                         marker_color="#0f766e", customdata=category[["sessions","base_sessions"]],
                         hovertemplate="%{y}<br>Complete path: %{x:.2%}<br>Purchases: %{customdata[0]:,} / %{customdata[1]:,}<extra></extra>"), row=2,col=1)
    fig.update_xaxes(title_text="Strict completed path / category sessions", tickformat=".0%", row=2,col=1)

    fig.add_trace(go.Heatmap(z=cohort_matrix.to_numpy(), x=[f"Week {x}" for x in cohort_matrix.columns],
                             y=cohort_matrix.index.astype(str), colorscale="Blues", zmin=0, zmax=1,
                             colorbar={"title":"Activity"}, text=cohort_matrix.to_numpy(),
                             texttemplate="%{text:.0%}",
                             hovertemplate="Cohort %{y}<br>%{x}<br>Activity retention %{z:.2%}<extra></extra>"), row=2,col=2)
    fig.update_yaxes(autorange="reversed", row=2,col=2)

    metric_order = ["retention_1", "retention_7"]
    metric_labels = {"retention_1":"Day 1", "retention_7":"Day 7"}
    colors = {"gate_30":"#2563eb", "gate_40":"#f97316"}
    for version in ["gate_30", "gate_40"]:
        group = group_metrics[group_metrics.version == version].set_index("metric").loc[metric_order]
        fig.add_trace(go.Scatter(
            x=[metric_labels[x] for x in metric_order], y=group.retention_rate,
            mode="lines+markers", name=version, marker={"color":colors[version],"size":9},
            error_y={"type":"data","symmetric":False,
                     "array":(group.wilson_95_high-group.retention_rate).tolist(),
                     "arrayminus":(group.retention_rate-group.wilson_95_low).tolist()},
            hovertemplate="%{x}<br>%{y:.2%}<extra>"+version+"</extra>"
        ), row=3,col=1)
    fig.update_yaxes(title_text="Retention", tickformat=".0%", row=3,col=1)

    ab_results = ab_results.set_index("metric").loc[metric_order].reset_index()
    diffs = ab_results.absolute_difference.to_numpy()*100
    low = ab_results.absolute_ci_95_low.to_numpy()*100
    high = ab_results.absolute_ci_95_high.to_numpy()*100
    fig.add_trace(go.Scatter(
        x=diffs, y=[metric_labels[x] for x in metric_order], mode="markers",
        marker={"color":"#7c3aed","size":10},
        error_x={"type":"data","symmetric":False,"array":high-diffs,"arrayminus":diffs-low},
        customdata=ab_results[["p_value_holm_two_metrics","relative_difference"]].to_numpy(),
        hovertemplate="%{y}<br>Absolute difference: %{x:.2f} pp<br>Holm p=%{customdata[0]:.4g}<br>Relative difference=%{customdata[1]:.2%}<extra></extra>"
    ), row=3,col=2)
    fig.add_vline(x=0, line_dash="dash", line_color="#6b7280", row=3,col=2)
    fig.update_xaxes(title_text="Percentage points", row=3,col=2)
    fig.update_yaxes(autorange="reversed", row=3,col=2)

    fig.update_layout(
        title={"text":f"Product analytics overview — A/B recommendation: {recommendation.recommendation}","x":0.5},
        template="plotly_white", barmode="group", height=1500, width=1500,
        margin={"l":90,"r":60,"t":110,"b":70}, legend={"orientation":"h","y":1.03,"x":0.02},
        font={"family":"Arial, sans-serif","size":12},
    )
    path = DASHBOARD / "index.html"
    fig.write_html(path, full_html=True, include_plotlyjs=True,
                   config={"responsive":True,"displaylogo":False},
                   div_id="product-analytics-dashboard")
    html = "\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()) + "\n"
    path.write_text(html, encoding="utf-8")
    if re.search(r'<script[^>]+src=["\']https?://', html, flags=re.IGNORECASE) \
            or path.stat().st_size == 0 or path.stat().st_size >= 20*1024*1024:
        raise RuntimeError("Dashboard HTML is not self-contained or exceeds 20 MB.")
    print(f"Dashboard tables: {[(name, len(frame), (OUTPUTS/name).stat().st_size) for name,frame in exports.items()]}")
    print(f"Self-contained Plotly dashboard: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
