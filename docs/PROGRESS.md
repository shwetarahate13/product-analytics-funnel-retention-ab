# Progress

## Milestone checklist

- [x] M0 — Repository skeleton, dependencies, and initial documentation committed and pushed to `main`.
- [x] M1 — Cleaned both REES46 months in DuckDB; committed the real cleaning log.
- [x] M2 — Strict-order and any-order funnel, segments, purchase-without-view count, and figures.
- [x] M3 — Executed Cookie Cats A/B notebook, proportion tests, bootstrap intervals, figures, and recommendation.
- [x] M4 — Weekly activity and purchase cohorts; excluded incomplete edge weeks and documented left-censoring.
- [x] M5 — Plain-language memo, full README, resume bullets, and interview notes.
- [x] M6 — Dashboard KPI/funnel/cohort exports, Tableau build guide, and self-contained Plotly HTML.
- [x] M7 — Final verification and public-repository checks.

## Final state

All milestones are committed and pushed to the public `main` branch at [product-analytics-funnel-retention-ab](https://github.com/shwetarahate13/product-analytics-funnel-retention-ab). M1 sampled 266,072 users, 5,515,310 events, and retained 5,496,601 cleaned events. M2 built 1,150,461 sessions; strict-order stages were 1,149,949 views, 114,246 ordered carts, and 45,611 ordered purchases. M3 used 90,189 Cookie Cats users, found SRM p=0.00861, and observed a −0.82 percentage-point day-7 difference for `gate_40` (Holm-adjusted p=0.00311); recommendation: DON'T SHIP. M4 included 204,242 users in seven complete first-event cohorts; week-1 activity retention was 23.10% among 176,787 eligible users.

The quick funnel, cohort, A/B notebook, and dashboard runs all completed again during M7. The M1 cleaning run was not repeated during final checks because it scans about 15 GB; it completed and was verified against both real source months in M1. Tracked files were scanned for secrets and sizes: no secrets, raw data, DuckDB files, or files over 20 MB were present. All aggregate CSVs were nonempty and under 5 MB, all five PNG figures exceeded 5 KB, and key output tables contained no null values. GitHub rendered the README successfully and local Markdown links resolved. GitHub and Kaggle credentials remain outside the repository.

`pandoc` and `weasyprint` were not installed, so the one-page decision memo remains Markdown as requested.

## Exact commands to reproduce

From the repository root, with Kaggle credentials configured outside Git and the source CSVs in ignored `data/raw/`:

```sh
source .venv/bin/activate
python scripts/run_cleaning.py
python scripts/run_funnel.py
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 notebooks/ab_test.ipynb
python scripts/run_cohorts.py
python scripts/build_dashboard.py
```

M1 scans both large REES46 CSVs; check disk space first. If both months and working space do not fit, use October only and document the reduced coverage. To confirm the published state:

```sh
git status --short --branch
git ls-remote origin refs/heads/main
gh repo view shwetarahate13/product-analytics-funnel-retention-ab --json name,url,visibility
git log --oneline -8
```
