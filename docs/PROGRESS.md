# Progress

## Milestone checklist

- [x] M0 — Repository skeleton, dependencies, and initial documentation committed and pushed to `main`.
- [x] M1 — Clean REES46 data in DuckDB; `outputs/cleaning_log.csv` produced from both months.
- [x] M2 — Session-level strict-order and any-order funnels with segmented outputs and figures.
- [x] M3 — Executed Cookie Cats A/B notebook, tests, bootstrap intervals, figures, and recommendation.
- [x] M4 — Weekly activity and purchase retention by cohort; excluded incomplete edge weeks and documented left-censoring.
- [x] M5 — Plain-language memo, full README, resume bullets, and interview notes.
- [ ] M6 — Dashboard exports, Tableau guide, and interactive Plotly dashboard.
- [ ] M7 — Final verification.

## Current state

GitHub authentication, the `gh api user` identity lookup, Kaggle CLI access, and dependency checks passed on 2026-12-02. M0–M4 are on public `main`. M1 sampled both months: 266,072 users, 5,515,310 sampled rows, and 5,496,601 cleaned rows. M2 built 1,150,461 sessions; strict-order stages were 1,149,949 views, 114,246 ordered carts, and 45,611 ordered purchases. M3 used 90,189 Cookie Cats users, found SRM p=0.00861, and observed a −0.82 percentage-point day-7 retention difference for `gate_40` (Holm-adjusted p=0.00311); recommendation: DON'T SHIP. M4 retained 204,242 users in seven complete first-event cohorts; week-1 activity retention was 23.10% among 176,787 eligible users. M5 documentation is complete. No `pandoc` or `weasyprint` executable is installed, so the one-page memo remains Markdown as specified. Raw data and the 207 MB cleaned Parquet stay under ignored `data/`; Kaggle credentials remain outside Git.

## Exact commands to resume

1. From the repository root: `source .venv/bin/activate`.
2. Check space with `df -h .`; source data and intermediate event-level outputs are large and remain gitignored.
3. M1 rerun: `python scripts/run_cleaning.py`; it reads whichever default REES46 month files exist in `data/raw/`.
4. Next, implement `scripts/build_dashboard.py`, `dashboard/TABLEAU_BUILD_GUIDE.md`, and the self-contained `dashboard/index.html` using the verified output CSVs; run `.venv/bin/python scripts/build_dashboard.py`.
5. For each milestone, verify every written number against its output CSV, update this checklist, stage only that milestone's named files, commit, and push to `main`.
