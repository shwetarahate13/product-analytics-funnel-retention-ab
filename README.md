# Product Analytics: Funnel, Retention and A/B Test

Portfolio project by **Shweta Rahate** ([@shwetarahate13](https://github.com/shwetarahate13)), targeting data and business analyst roles.

> Analysis and findings will be added only after the source datasets are downloaded and the pipeline has been run. No synthetic or placeholder data will be used for reported results.

## Project status

The repository is being built around two public Kaggle datasets: REES46 eCommerce behavior (October and November 2019) and the Cookie Cats mobile game A/B test. See [progress](docs/PROGRESS.md) and [setup requirements](docs/SETUP_NEEDED.md).

## Business problem

The planned analysis will identify where eCommerce sessions leave the view → cart → purchase journey, describe customer activity and purchase retention by acquisition week, and assess whether moving the Cookie Cats gate from level 30 to 40 changes retention.

## Planned methods

- Clean and sample complete users in DuckDB, preserving all events for sampled users.
- Compare strict-order and any-order session funnel definitions.
- Build weekly first-event cohorts and weekly activity and purchase retention.
- Estimate retention differences between randomized A/B groups with proportion tests and bootstrap intervals.

Definitions, findings, figures, and reproducible commands will be documented here after execution on the real source data.

## Data access

Data files are excluded from Git. Download steps will be documented once Kaggle access is available. See [SETUP_NEEDED.md](docs/SETUP_NEEDED.md).

## Known limitations

- Findings and outputs are not available yet because Kaggle credentials are missing and the data have not been downloaded.
- GitHub publishing is not available yet because the configured `gh` token is invalid.
- No Tableau workbook is part of this project; the planned Tableau build guide and dashboard assets will be included after analysis.
