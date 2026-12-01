# Decision memo: protect retention while improving conversion

**To:** Product lead
**From:** Shweta Rahate
**Date:** December 2, 2026
**Decision:** **DON'T SHIP gate_40** based on this test; investigate the allocation mismatch and rerun before making a launch decision.

## What the data says

The eCommerce funnel covers 1,150,461 sessions in the deterministic 5% user sample. In the strict sequence, 1,149,949 sessions viewed a product, 114,246 reached cart after a view, and 45,611 purchased after that cart. That is a 9.93% view-to-cart rate and a 39.92% cart-to-purchase rate. The largest measured loss is between view and cart. Another 325 purchase sessions had no view; those remain in the any-order count but cannot qualify for the strict sequence. ([funnel outputs](../outputs/funnel_overall.csv), [sessions without a view](../outputs/purchase_sessions_without_view.csv))

The Cookie Cats test includes 90,189 users. The expected split was 50/50, but the groups contain 44,700 and 45,489 users. The imbalance check gives p=0.00861, so assignment and exposure logs should be checked before relying on the test. Day-7 retention was 19.02% for gate 30 and 18.20% for gate 40, a decline of 0.82 percentage points (adjusted p=0.00311; 95% bootstrap interval −1.32 to −0.31 points). Day-1 retention also fell by 0.59 points, but that difference was not statistically significant (p=0.0744). ([A/B results](../outputs/ab_test_results.csv), [SRM check](../outputs/ab_test_srm.csv))

For users in complete first-event cohorts, week-1 activity retention was 23.10% and purchase retention was 2.55% among 176,787 users with a full week of follow-up. ([cohort headline](../outputs/cohort_headline.csv))

## Recommended actions

1. **Check randomization and exposure logging first.** The SRM p-value of 0.00861 is a warning that the observed groups differ from the expected allocation.
2. **Keep gate 30 while the test is investigated.** Gate 40 produced lower day-7 retention, with an interval entirely below zero. This dataset also lacks revenue and lifetime-value measures.
3. **Test ways to move more product viewers into cart.** Only 9.93% of strict-funnel viewers reached cart. Start with the category breakdown, then run a controlled product-page or add-to-cart test.
4. **Use complete follow-up and business guardrails in the next test.** Week-1 activity retention is 23.10%, while week-1 purchase retention is 2.55%; include both engagement and monetization outcomes.

## Risks

The eCommerce findings describe a 5% user sample. First recorded cohort activity is not necessarily a customer's first-ever activity (left-censoring), and edge weeks were excluded because they were partial. The Cookie Cats allocation mismatch should be resolved before treating its effect estimate as reliable.
