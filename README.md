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

## Reproduce the current analysis

```sh
source .venv/bin/activate
python scripts/run_cleaning.py
python scripts/run_funnel.py
```

The cleaning runner writes the ignored sample Parquet and a small aggregate log. The funnel runner writes aggregate CSVs and figures. Dependency versions are pinned in [requirements.txt](requirements.txt).

## Remaining work

Cookie Cats A/B testing, weekly cohorts and retention, the decision memo, interview/resume notes, and dashboard assets are tracked in [docs/PROGRESS.md](docs/PROGRESS.md).

## Known limitations

- The eCommerce analysis uses a deterministic approximately 5% user sample; results describe this sample.
- Funnel session attributes use the first viewed product (or first event if there is no view), although a session can span multiple categories or brands.
- Any-order counts ignore sequence; their stage ratios are descriptive event-presence ratios, not causal step conversions.
- Users first seen in the available data may have visited earlier; the cohort analysis will document this left-censoring caveat.
- No Tableau workbook is included; the project will provide a build guide and dashboard-ready assets.
