# Product Analytics: Funnel, Retention and A/B Test

Portfolio project by **Shweta Rahate** ([@shwetarahate13](https://github.com/shwetarahate13)), targeting data and business analyst roles.

## Business problem

This project measures where eCommerce sessions leave the view → cart → purchase journey, tracks activity and purchase retention by weekly cohort, and tests whether moving the Cookie Cats gate from level 30 to 40 changes retention.

## Data

- [REES46 eCommerce behavior data](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store), October and November 2019.
- [Cookie Cats mobile game A/B test](https://www.kaggle.com/datasets/yufengsui/mobile-games-ab-testing), file `cookie_cats.csv`.

Data were downloaded with the Kaggle CLI into `data/raw/`. The raw CSVs and processed event-level sample are gitignored and are not published. Download instructions are in [docs/SETUP_NEEDED.md](docs/SETUP_NEEDED.md).

## Cleaning method and results

DuckDB reads both REES46 CSVs and includes all events for users where `hash(user_id) % 20 = 0`, an approximately 5% user sample. The cleaning step parses event timestamps as UTC, keeps the four requested event types, drops rows with missing keys or invalid timestamps/prices, removes exact duplicate events, labels missing brand/category values `unknown`, and derives `event_date`, Monday-based `event_week`, and `category_main`.

The executed cleaning log is [outputs/cleaning_log.csv](outputs/cleaning_log.csv):

| Cleaning measure | Rows |
| --- | ---: |
| Sampled users | 266,072 |
| Sampled event rows before cleaning | 5,515,310 |
| Dropped invalid event type | 0 |
| Dropped missing required keys | 0 |
| Dropped invalid timestamp | 0 |
| Dropped null, nonpositive, or nonfinite price | 12,406 |
| Dropped exact duplicates | 6,303 |
| Cleaned sampled events | 5,496,601 |

The cleaned sample covers 2019-10-01 through 2019-11-30 and is stored locally at `data/processed/cleaned_sample.parquet`. It contains 5,496,601 rows from 265,990 users after cleaning.

## Funnel definitions

A session is keyed by `(user_id, user_session)`. The headline **strict-order funnel** uses each session's first view, first cart, and first purchase timestamps: the cart stage requires first view < first cart, and purchase requires first view < first cart < first purchase. Counts are monotonic by construction. The **any-order version** counts sessions with each event type regardless of sequence; those counts are presence measures and need not be monotonic.

For category, brand, price, and week segmentation, a session is attributed to its first viewed product, falling back to its first event when it has no view. The analysis reports the top 8 categories by sessions, up to 10 brands with at least 100 sessions, quartiles of session price, and week of the first event. The price quartiles are 69.47, 171.18, and 380.70 in the dataset's price units.

## Funnel findings

The cleaned sample contains **1,150,461 sessions**. In the strict-order funnel, **1,149,949** sessions had a view, **114,246** had a later first cart (9.93% of viewed sessions), and **45,611** had a later first purchase (39.92% of strict cart-stage sessions; 3.96% of all sessions). The any-order counts were **1,149,949 views**, **115,525 carts**, and **69,909 purchases**.

There were **325 purchase sessions without a view**, or **0.46%** of purchase sessions. These are excluded from the strict-order funnel by definition and remain in the any-order purchase count. Full stage counts, conversions, and drop-offs are in [outputs/funnel_overall.csv](outputs/funnel_overall.csv); category, brand, price, and week results are in [outputs/funnel_segments.csv](outputs/funnel_segments.csv).

![Strict-order and any-order session funnel counts](figures/funnel_overall.png)

![Strict-order purchase rate by top category](figures/funnel_category_strict_rate.png)

## Cookie Cats A/B test

The executed [notebook](notebooks/ab_test.ipynb) checks all 90,189 rows, finds no duplicate `userid` values, and compares `gate_40` with `gate_30`. Group sizes are 45,489 and 44,700 respectively. Against an expected 50/50 split, the sample-ratio-mismatch test gives χ²(1)=6.90 and p=0.00861; this is a release risk that should be investigated before relying on the treatment estimate.

| Metric | gate_30 | gate_40 | Difference (gate_40 − gate_30) | Two-sided p | Holm-adjusted p | 95% bootstrap CI for absolute difference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Day 1 retention | 44.82% | 44.23% | −0.59 pp (−1.32% relative) | 0.0744 | 0.0744 | [−1.25, 0.06] pp |
| Day 7 retention | 19.02% | 18.20% | −0.82 pp (−4.31% relative) | 0.00155 | 0.00311 | [−1.32, −0.31] pp |

Intervals use 10,000 user-level bootstrap resamples with seed 42. Holm adjustment covers the two retention metrics. The day-7 decline is statistically significant after adjustment; its point estimate is about 8 fewer retained users per 1,000. The project uses a 1 percentage-point day-7 lift as a practical launch threshold, because no business value model is available.

**Recommendation: DON'T SHIP gate_40.** It does not improve day-7 retention, the observed decline is statistically significant, and the allocation check flags a sample-ratio mismatch. Investigate the assignment and exposure logging, then validate any revised gate in a fresh randomized test with engagement and monetization guardrails.

`sum_gamerounds` has a long tail: the 3×IQR upper fence is 189 rounds, 5,704 users (6.32%) exceed it, and the maximum is 49,854. These users remain in both retention tests because rounds are not part of the binary retention outcomes. The rounds figure clips its display at the 99.5th percentile (623 rounds) only.

![Day 1 and day 7 retention by gate with Wilson intervals](figures/ab_test_retention.png)

![Cookie Cats game-round distribution with display clipping](figures/ab_test_gamerounds.png)

The saved A/B outputs are [data checks](outputs/ab_test_data_checks.csv), [group balance and SRM](outputs/ab_test_group_balance.csv), [retention test results](outputs/ab_test_results.csv), [bootstrap intervals](outputs/ab_test_bootstrap_ci.csv), [outlier summary](outputs/ab_test_outliers.csv), and [recommendation](outputs/ab_test_recommendation.csv).

## Weekly cohorts and retention

The cohort is the Monday-start week of a sampled user's first recorded event. The source covers 2019-10-01 through 2019-11-30. Its first event week (starting 2019-09-30) and last event week (starting 2019-11-25) are partial, so both are excluded from the headline cohort and weekly activity calculations. Headline follow-up uses complete weeks from 2019-10-07 through 2019-11-18; later cohort-age rows are included only when that full follow-up week is observable.

Weekly activity retention counts a cohort user with at least one event in that week; weekly purchase retention counts a user with at least one purchase. Week 0 is the cohort week. Each later week uses only cohorts with a complete observation period for that week.

This leaves **7 complete cohort weeks and 204,242 eligible cohort users**; 61,748 users whose first recorded event fell in an incomplete edge week are excluded. At week 1, across six cohorts with complete follow-up, **40,844 of 176,787 users were active (23.10%)**, and **4,504 made a purchase (2.55%)**. At week 2, activity retention was **19.58%** and purchase retention was **2.07%** among 147,423 eligible users. Denominators narrow for later weeks as newer cohorts lack complete follow-up.

![Weekly activity retention by first-event cohort week](figures/cohort_retention_heatmap.png)

The cohort outputs are [activity retention](outputs/cohort_activity_retention.csv), [purchase retention](outputs/cohort_purchase_retention.csv), [headline weekly retention](outputs/cohort_headline.csv), and [calendar/exclusion summary](outputs/cohort_summary.csv). A user's first recorded event in this dataset does not prove the user is a new customer; earlier activity may predate the available data (left-censoring).

## Interactive dashboard

Open the [self-contained Plotly dashboard](dashboard/index.html) locally; it embeds Plotly.js and does not load chart code from a CDN. The matching [dashboard KPI](outputs/dashboard_kpis.csv), [funnel](outputs/dashboard_funnel.csv), and [cohort](outputs/dashboard_cohort.csv) exports are small aggregated tables. The [Tableau build guide](dashboard/TABLEAU_BUILD_GUIDE.md) describes sheets, fields, and charts for a separate workbook; no Tableau workbook is included.

## Reproduce the current analysis

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# Download Kaggle data using docs/SETUP_NEEDED.md; keep credentials outside Git.
python scripts/run_cleaning.py
python scripts/run_funnel.py
.venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 notebooks/ab_test.ipynb
python scripts/run_cohorts.py
python scripts/build_dashboard.py
```

The cleaning runner writes the ignored sample Parquet and a small aggregate log. The funnel and cohort runners write aggregate CSVs and figures. The notebook writes A/B tables and figures. The dashboard runner exports dashboard CSVs and builds the self-contained HTML. Dependency versions are pinned in [requirements.txt](requirements.txt).

## Technology

Python 3.9.6; DuckDB 1.2.2; pandas 2.2.3; NumPy 1.26.4; SciPy 1.13.1; statsmodels 0.14.4; Matplotlib 3.9.4; seaborn 0.13.2; Plotly 6.0.1; Jupyter 1.1.1 / nbconvert 7.16.6; and Kaggle CLI 1.6.17. Versions are pinned in [requirements.txt](requirements.txt).

## Portfolio documents

- [Decision memo](memo/decision_memo.md)
- [Resume bullets](docs/RESUME_BULLETS.md)
- [Interview notes](docs/INTERVIEW_NOTES.md)
- [Interactive Plotly dashboard](dashboard/index.html)
- [Tableau build guide](dashboard/TABLEAU_BUILD_GUIDE.md)

## Remaining work

Final verification and public-repository checks are tracked in [docs/PROGRESS.md](docs/PROGRESS.md).

## Known limitations

- The eCommerce analysis uses a deterministic approximately 5% user sample; results describe this sample.
- Funnel session attributes use the first viewed product (or first event if there is no view), although a session can span multiple categories or brands.
- Any-order counts ignore sequence; their stage ratios are descriptive event-presence ratios, not causal step conversions.
- The Cookie Cats sample-ratio-mismatch p-value is 0.00861; assignment/exposure logging should be checked before acting on the A/B estimate.
- The Cookie Cats dataset listing reports an unknown license; raw data are not redistributed in this repository.
- Users first seen in the available data may have visited earlier; cohorts are first-recorded-event cohorts, not necessarily new customers.
- No Tableau workbook is included; the build guide is for a workbook the portfolio owner will create.
