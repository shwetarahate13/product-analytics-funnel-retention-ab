# Progress

## Milestone checklist

- [x] M0 — Repository skeleton, dependencies, and initial documentation committed and pushed to `main`.
- [ ] M1 — Clean REES46 data in DuckDB (next).
- [ ] M2 — Session funnel analysis.
- [ ] M3 — Cookie Cats A/B test.
- [ ] M4 — Weekly cohorts and retention.
- [ ] M5 — Stakeholder memo, full README, and interview/resume notes.
- [ ] M6 — Dashboard exports, Tableau guide, and interactive Plotly dashboard.
- [ ] M7 — Final verification.

## Current state

GitHub authentication, the `gh api user` identity lookup, Kaggle CLI access, and dependency checks passed on 2026-12-02. The pinned packages are installed in `.venv/`; the GitHub repository is public. Kaggle credentials remain outside this repository, and `data/` is gitignored. The REES46 files total about 14.7 GB uncompressed; pre-flight showed 19 GiB free, so check disk space before each download and remove each download archive after confirming extraction. If both months plus working space do not fit, use October only and document that scope.

## Exact commands to resume

1. From the repository root: `source .venv/bin/activate`.
2. Check space: `df -h .`.
3. Download each required file with the commands in [SETUP_NEEDED.md](SETUP_NEEDED.md), verify it exists and has a sensible nonzero size, then remove its temporary `.zip` archive. Keep `data/` out of Git.
4. Run M1 with `python scripts/run_cleaning.py`; run later milestone scripts as they are added, and inspect only aggregated outputs.
5. For each milestone, verify the listed outputs and checks, update this checklist, stage only that milestone's named files, commit, and push to `main`.
