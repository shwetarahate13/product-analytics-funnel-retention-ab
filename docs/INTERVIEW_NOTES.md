# Interview notes

## Project in one minute

I analyzed a deterministic 5% user sample of REES46 eCommerce events from October and November 2019, plus a separate Cookie Cats randomized test. DuckDB cleans the event data and builds the session funnel and weekly cohorts. A Jupyter notebook compares retention between the two game-gate groups. The main product recommendation is **DON'T SHIP gate 40 yet**: day-7 retention is lower, and the sample-ratio check flags a group-allocation mismatch. The data and outputs are linked in the README; raw event data remain outside Git.

## How each method works

### User-level sampling and cleaning

The SQL filters users with `hash(user_id) % 20 = 0`. Sampling users rather than rows keeps every event for each selected person, so sessions and user histories remain internally complete. The hash rule makes the sample reproducible under the pinned DuckDB version. The cleaner parses timestamps as UTC, keeps `view`, `cart`, `remove_from_cart`, and `purchase`, drops invalid keys/timestamps/prices, removes exact duplicate events, fills missing brand/category values with `unknown`, and derives event date, week, and main category. The executed counts are in [outputs/cleaning_log.csv](../outputs/cleaning_log.csv).

### Strict-order and any-order funnel

A session is `(user_id, user_session)`. The strict funnel uses the first timestamp for each event type and counts a cart only if the first view precedes the first cart, then counts purchase only if the first cart precedes the first purchase. The any-order funnel counts whether an event type appeared anywhere in the session, ignoring sequence. It is useful as a comparison, but its rates are not step-by-step causal conversions. Purchases with no view are included in any-order counts and excluded from the strict path. See [funnel outputs](../outputs/funnel_overall.csv) and [purchase sessions without a view](../outputs/purchase_sessions_without_view.csv).

For segment charts, each session is assigned to the first viewed product's category and brand, falling back to its first event if no view exists. Category segments are the top 8 by sessions. Brand segments include the top 10 brands with at least 100 sessions. Price bands use quartiles of the session's first-view price (or first event price when no view exists). Week is based on the first event.

### Weekly cohorts and retention

A cohort is the Monday-start week of a user's first recorded event. Weekly activity retention counts a cohort user with any event in a later week; weekly purchase retention counts a user with at least one purchase that week. The denominator for each age week includes only cohorts with complete observation for that full follow-up week. The first and last partial calendar weeks are excluded to avoid comparing partial periods with full weeks. Users first seen in the data may have been active before it began; this is left-censoring, so the cohorts are not guaranteed to be new customers. See [cohort headline](../outputs/cohort_headline.csv) and [calendar summary](../outputs/cohort_summary.csv).

### A/B test

The randomized unit is `userid`. The sample-ratio-mismatch check compares observed group sizes with the expected 50/50 split using a chi-square test. It produced p=0.00861, which should prompt an assignment and exposure-logging audit.

For each binary retention outcome, the notebook compares gate 40 minus gate 30 with a two-sided two-proportion z-test. It also bootstraps users 10,000 times with seed 42. Since outcomes are binary, resampling users can be calculated with binomial draws from the observed success count and group size. The notebook reports 95% percentile intervals for absolute and relative differences and applies Holm correction across day-1 and day-7 retention. The correction lowers the chance of a false positive when testing both outcomes.

`sum_gamerounds` is strongly right-skewed. The notebook flags values above a 3×IQR upper fence and clips the histogram display at p99.5. It keeps all users in retention analyses because no user is removed from or reweighted in the randomized outcome comparison based on game rounds.

Statistical significance describes how incompatible the observed data are with a zero difference under the test assumptions. Practical significance asks whether the size of a change matters to the product. This project uses a 1 percentage-point day-7 lift as a conservative launch threshold; actual business value would require revenue or lifetime-value data.

## Likely interview questions

### Why sample users instead of events?

Row sampling can keep some events from a user and drop others, damaging session sequences. A stable hash filter includes all events for selected users while reducing data volume. The 5% sample is deterministic but is still only a sample; estimates may vary from full-population results.

### Why does the strict funnel have fewer purchases than the any-order funnel?

The strict definition requires the first view, first cart, and first purchase to occur in that order. Any-order only checks event presence. In this sample, 45,611 sessions completed the strict path, compared with 69,909 sessions containing a purchase in any order. Another 325 purchase sessions had no view at all. These counts are in [outputs/funnel_overall.csv](../outputs/funnel_overall.csv) and [outputs/purchase_sessions_without_view.csv](../outputs/purchase_sessions_without_view.csv).

### What is the largest eCommerce funnel opportunity?

In the strict sequence, 114,246 of 1,149,949 view sessions reached cart, a 9.93% conversion. The view-to-cart stage accounts for the largest drop in absolute session count. I would inspect the category breakdown, then test a product-page or add-to-cart improvement.

### What does the A/B result say, and would you launch gate 40?

No. Day-7 retention was 19.02% for gate 30 and 18.20% for gate 40: −0.82 percentage points, with a 95% bootstrap interval from −1.32 to −0.31 points and Holm-adjusted p=0.00311. The group-size check also flags p=0.00861. I would investigate the assignment and exposure pipeline before trusting the estimate and would not launch gate 40 based on these results. See [outputs/ab_test_results.csv](../outputs/ab_test_results.csv) and [outputs/ab_test_srm.csv](../outputs/ab_test_srm.csv).

### How did you handle the game-round outliers?

The 3×IQR fence is 189 rounds; 5,704 users are above it and the maximum is 49,854. I retained them in the retention test because retention is a separate binary outcome. The histogram clips only its display at the 99.5th percentile. See [outputs/ab_test_outliers.csv](../outputs/ab_test_outliers.csv).

### Why exclude the first and last calendar weeks?

The first week starts before the data begins and the last week ends after it stops. Comparing partial weeks with full weeks would distort activity and purchase rates. Headline cohorts use complete weeks from 2019-10-07 through 2019-11-18, and later cohort ages use only users with full follow-up.

### What is the main cohort caveat?

The first observed event may not be a user's first event ever. Without earlier history, a “new” cohort may include returning users, which is left-censoring. I describe these as first-recorded-event cohorts rather than new-customer cohorts.

### What would you test next?

First fix or explain the sample-ratio mismatch and rerun the gate comparison with assignment and exposure logged. Predeclare the minimum meaningful retention effect, then include revenue, progression, and engagement guardrails. For eCommerce, test a product-page change aimed at improving the view-to-cart step and monitor downstream purchase conversion.

## Dashboard scope

The project provides aggregate CSVs and a Plotly dashboard. It does not include a Tableau workbook; the Tableau build guide is intended for the portfolio owner to use.
