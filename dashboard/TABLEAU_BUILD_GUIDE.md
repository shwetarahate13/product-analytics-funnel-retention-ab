# Tableau build guide

No Tableau workbook is included. Build the views below from the aggregate CSVs in `outputs/`; they are small, contain no raw event rows, and can be joined in Tableau using the described keys.

## Data sources

1. `dashboard_kpis.csv` — headline cards. Fields: `dataset`, `metric`, `value`, `unit`, `source_output`.
2. `dashboard_funnel.csv` — overall and segmented funnel rows. Fields: `segment_type`, `segment_value`, `funnel_type`, `stage_order`, `stage`, `sessions`, `base_sessions`, `conversion_denominator_sessions`, `conversion_basis`, `conversion_from_previous`, `dropoff_from_previous`.
3. `dashboard_cohort.csv` — weekly activity and purchase retention in long form. Fields: `cohort_week`, `week_number`, `cohort_size`, `users`, `retention_rate`, `metric` (`activity` or `purchase`).
4. Existing A/B sources: `ab_test_group_metrics.csv`, `ab_test_results.csv`, `ab_test_srm.csv`, and `ab_test_recommendation.csv`.

## Suggested dashboard sheets

### 1. Overview KPI cards

Filter `dashboard_kpis.csv` by `dataset`. Show `total_sessions`, `strict_full_path_rate`, `week1_activity_retention`, and `gate40_minus_gate30_day7_difference`. Use `metric` as the label and format values according to `unit`. Keep the Cookie Cats result separate from eCommerce cards because it comes from a different product and experiment.

### 2. Funnel comparison

Use `dashboard_funnel.csv`. Filter to `segment_type = overall`; put `stage` on Columns, `sessions` on Rows, and `funnel_type` on Color. Sort by `stage_order`. Add `conversion_from_previous` and `dropoff_from_previous` to tooltips. Explain that any-order is event presence and does not require sequence.

### 3. Segment drill-down

Use the same file. Add filters for `segment_type`, `segment_value`, and `funnel_type`. Plot `sessions` by `stage` and display conversion/drop-off in tooltips. Category rows are top 8 by sessions; brand rows meet the 100-session minimum; price bands are quartiles; week is the first session-event week.

### 4. Cohort retention heatmap

Use `dashboard_cohort.csv`. Put `week_number` on Columns and `cohort_week` on Rows, color by `retention_rate`, and filter `metric` between activity and purchase. Show `cohort_size` and `users` in tooltips. Later-age denominators narrow because only cohorts with a fully observed follow-up week are included.

### 5. A/B retention and decision

Plot `ab_test_group_metrics.csv` as day-1/day-7 retention by `version`, with `wilson_95_low` and `wilson_95_high` as interval endpoints. Add the absolute differences, bootstrap intervals, and Holm-adjusted p-values from `ab_test_results.csv` as a separate effect view. Display the SRM p-value from `ab_test_srm.csv` and the decision from `ab_test_recommendation.csv` prominently; the current data flags an allocation mismatch and recommends DON'T SHIP.

## Filters and cautions

- Keep eCommerce and Cookie Cats in separate dashboard sections; their denominators are unrelated.
- Label rates as percentages and counts as sessions or users.
- Do not sum rates across categories, weeks, or cohort ages.
- Retain the `segment_type` and `funnel_type` filters so strict and any-order definitions are not mixed.
- The cohort date coverage is 2019-10-07 through 2019-11-18 for complete-week headline data; document the partial-edge exclusions and left-censoring caveat.
- This guide is for a workbook the portfolio owner will build. It does not claim that a Tableau workbook exists.
