# Product Analytics: Funnel, Retention and A/B Test

Portfolio project by **Shweta Rahate** ([@shwetarahate13](https://github.com/shwetarahate13)), targeting data and business analyst roles.

## Business problem

The project examines where eCommerce sessions leave the view → cart → purchase journey, how activity and purchases persist across weekly cohorts, and whether moving the Cookie Cats gate from level 30 to 40 changes retention.

## Data

- [REES46 eCommerce behavior data](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store), October and November 2019.
- [Cookie Cats mobile game A/B test](https://www.kaggle.com/datasets/yufengsui/mobile-games-ab-testing), file `cookie_cats.csv`.

The CSVs are downloaded with the Kaggle CLI into `data/raw/`. `data/` is gitignored; raw and processed event-level data are not published. See [data setup](docs/SETUP_NEEDED.md).

## Cleaning status and results

M1 is complete. DuckDB reads both REES46 CSVs and includes all events for users where `hash(user_id) % 20 = 0`, an approximately 5% user sample. It parses event timestamps as UTC, keeps the four requested event types, drops rows with missing keys or invalid timestamps/prices, removes exact duplicate events, labels missing brand/category values `unknown`, and derives `event_date`, Monday-based `event_week`, and `category_main`.

The executed cleaning log is [outputs/cleaning_log.csv](outputs/cleaning_log.csv). The sequential row counts are:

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

The cleaned sample covers 2019-10-01 through 2019-11-30 and is stored locally at `data/processed/cleaned_sample.parquet`; it is ignored by Git. Exact counts by source month are in the cleaning log.

## Planned analysis

- Compare strict-order and any-order session funnel definitions.
- Build weekly first-event cohorts and weekly activity and purchase retention.
- Test Cookie Cats retention differences with two-sided proportion tests and bootstrap confidence intervals.
- Produce a stakeholder memo, Tableau-ready CSVs, a build guide, and an interactive Plotly dashboard.

Definitions, figures, and findings will be added after their analysis scripts run on the real downloaded data. No synthetic or placeholder data are used for reported results.

## Reproduce the cleaning step

```sh
source .venv/bin/activate
python scripts/run_cleaning.py
```

The runner samples users in DuckDB and writes the small aggregate log to `outputs/cleaning_log.csv`. Its event-level Parquet is written under ignored `data/processed/`. Required Python versions are pinned in [requirements.txt](requirements.txt).

## Known limitations

- Funnel, retention, and A/B findings are not computed yet; M2–M6 remain in [progress](docs/PROGRESS.md).
- The eCommerce analysis uses a deterministic approximately 5% user sample, so results describe that sample.
- Users first seen in the available data may have visited earlier; later cohort work will document this left-censoring caveat.
- No Tableau workbook is included; the project will provide a build guide and dashboard-ready assets.
