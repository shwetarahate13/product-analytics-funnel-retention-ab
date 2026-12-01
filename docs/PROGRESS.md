# Progress

## Milestone checklist

- [x] M0 — Repository skeleton, dependencies, and initial documentation committed and pushed to `main`.
- [x] M1 — Clean REES46 data in DuckDB; `outputs/cleaning_log.csv` produced from both months.
- [x] M2 — Session-level strict-order and any-order funnels with segmented outputs and figures.
- [ ] M3 — Cookie Cats A/B test (next).
- [ ] M4 — Weekly cohorts and retention.
- [ ] M5 — Stakeholder memo, full README, and interview/resume notes.
- [ ] M6 — Dashboard exports, Tableau guide, and interactive Plotly dashboard.
- [ ] M7 — Final verification.

## Current state

GitHub authentication, the `gh api user` identity lookup, Kaggle CLI access, and dependency checks passed on 2026-12-02. M0 and M1 are on public `main`. M1 sampled both months: 266,072 users, 5,515,310 sampled rows, and 5,496,601 cleaned rows. M2 built 1,150,461 sessions; strict-order stages were 1,149,949 views, 114,246 ordered carts, and 45,611 ordered purchases. The verified aggregate tables and figures are committed. Raw data and the 207 MB cleaned Parquet stay under ignored `data/`; Kaggle credentials remain outside Git.

## Exact commands to resume

1. From the repository root: `source .venv/bin/activate`.
2. Check space with `df -h .`; source data and intermediate event-level outputs are large and remain gitignored.
3. M1 rerun: `python scripts/run_cleaning.py`; it reads whichever default REES46 month files exist in `data/raw/`.
4. Next, create and execute `notebooks/ab_test.ipynb` with `.venv/bin/jupyter nbconvert --to notebook --execute --inplace notebooks/ab_test.ipynb`.
5. For each milestone, verify the listed outputs and checks, update this checklist, stage only that milestone's named files, commit, and push to `main`.
