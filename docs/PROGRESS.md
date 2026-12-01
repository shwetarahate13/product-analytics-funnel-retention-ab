# Progress

## Milestone checklist

- [x] M0 — Repository skeleton, dependencies, and initial documentation committed and pushed to `main`.
- [x] M1 — Clean REES46 data in DuckDB; `outputs/cleaning_log.csv` produced from both months.
- [ ] M2 — Session funnel analysis (next).
- [ ] M3 — Cookie Cats A/B test.
- [ ] M4 — Weekly cohorts and retention.
- [ ] M5 — Stakeholder memo, full README, and interview/resume notes.
- [ ] M6 — Dashboard exports, Tableau guide, and interactive Plotly dashboard.
- [ ] M7 — Final verification.

## Current state

GitHub authentication, the `gh api user` identity lookup, Kaggle CLI access, and dependency checks passed on 2026-12-02. M0 is on public `main`. M1 sampled both months: 266,072 users, 5,515,310 sampled rows, and 5,496,601 cleaned rows. The real cleaning log is committed at `outputs/cleaning_log.csv`; the 207 MB cleaned Parquet stays under ignored `data/processed/`. Kaggle credentials remain outside Git and `data/` is gitignored.

## Exact commands to resume

1. From the repository root: `source .venv/bin/activate`.
2. Check space with `df -h .`; source data and intermediate event-level outputs are large and remain gitignored.
3. M1 rerun: `python scripts/run_cleaning.py`; it reads whichever default REES46 month files exist in `data/raw/`.
4. Next, implement `sql/02_funnel.sql` and `scripts/run_funnel.py`, then run `.venv/bin/python scripts/run_funnel.py` against `data/processed/cleaned_sample.parquet`.
5. For each milestone, verify the listed outputs and checks, update this checklist, stage only that milestone's named files, commit, and push to `main`.
