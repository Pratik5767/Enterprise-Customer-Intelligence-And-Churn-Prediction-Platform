# Retention Campaign Report: [SYNTHETIC DEMO] Retention calls 20261201-130426

> **SYNTHETIC DEMO DATA.** Outreach and retention outcomes below were simulated to test the software. They are not real results.

## 1. Campaign

| item | value |
|---|---|
| Type | phone_call |
| Owner | demo.manager@example.com |
| Status | completed |
| Target segment | Critical and Priority customers (Module 4 ranks 1-2) |
| Selection rule | {"priority_ranks": [1, 2]} |
| Start date | 2026-12-01 |
| Retention outcomes due from | 2027-03-01 |
| Design | randomised holdout |
| Holdout share | 25% |
| Cost per contact attempt | 30.0 |
| Incentive cost per accepted offer | 25.0 |
| Fixed cost | 0.0 |

## 2. Outreach and participation

| item | value |
|---|---|
| Customers enrolled | 547 |
| In the campaign group | 410 |
| In the holdout (not contacted) | 137 |
| Contact attempted | 410 |
| Reached | 355 |
| Reach rate (reached / attempted) | 86.6% |
| Unreachable after repeated attempts | 55 |
| Not yet contacted | 0 |
| Overdue follow-ups | 0 |
| Offers accepted | 129 |
| Acceptance rate (accepted / reached) | 36.3% |
| Declined | 109 |

## 3. Costs

| item | value |
|---|---|
| Contact attempts | 726.0 |
| Contact cost | 21780.0 |
| Incentive cost | 3225.0 |
| Fixed cost | 0.0 |
| **Total cost** | 25005.0 |
| Variable cost per customer reached | 70.44 |

## 4. Retention outcomes by group

| group | customers | outcomes_known | coverage_pct | retained | retention_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|---|---|
| treatment | 410 | 410 | 100.0 | 274 | 66.8 | 62.1 | 71.2 |
| control | 137 | 137 | 100.0 | 55 | 40.1 | 32.3 | 48.5 |

## 5. What can and cannot be concluded

**Customers assigned to the campaign were retained at 66.8% versus 40.1% in the randomised holdout group (difference +26.7 points, 95% CI +17.1 to +35.7; n = 410 vs 137). Because customers were assigned at random, this gap is unlikely to be chance and can be attributed to the campaign (measured per customer assigned, whether or not each was reached). Treat this with caution: see the data-quality warnings.**

- Warning: The two groups differ noticeably at enrolment on: Tenure (months).
- This is measured per customer *assigned*, including those who could not be reached.
- One campaign in one period is one experiment; repeat it before treating the result as general.

## 6. Money impact

| item | value |
|---|---|
| Additional customers retained (estimate) | 109.4 (95% CI 70.1 to 146.2) |
| Incremental revenue (estimate) | 122,647 |
| Total campaign cost | 25,005 |
| Net benefit (estimate) | 97,642 (range 53,557 to 138,923) |
| Return on cost | 390% |
| Cost per additional customer retained | 229 |

Assumptions: a retained customer is worth 12 months of their monthly charges; customers with unknown outcomes behave like those with known outcomes. If the range includes negative values, the campaign may not have paid for itself.

## 7. Were the groups alike at the start? (randomisation check)

| measure | campaign_group | holdout_group | smd |
|---|---|---|---|
| Churn probability at enrolment | 0.542 | 0.546 | -0.024 |
| Monthly charges | 93.434 | 94.395 | -0.092 |
| Tenure (months) | 25.654 | 28.365 | -0.142 |
| Share on month-to-month | 0.907 | 0.934 | -0.1 |

SMD values above about 0.1 in absolute size mean the groups differ at enrolment.

## 8. Reached vs not reached (descriptive only, not an effect estimate)

| contact | customers | avg_risk_at_enrolment_pct | retention_rate_pct |
|---|---|---|---|
| not reached | 55 | 58.4 | 27.3 |
| reached | 355 | 53.6 | 73.0 |

Compare the starting risk of the two rows. Customers who can be reached are usually different from those who cannot, so a gap in retention here mixes the campaign with that difference. Use section 5 for any statement about the campaign's effect.

## 9. By priority segment (exploratory)

| priority_segment_at_enrollment | campaign_n | holdout_n | campaign_retention_pct | holdout_retention_pct | difference_pts | reliable |
|---|---|---|---|---|---|---|
| Critical: high value, high risk | 68 | 22 | 61.8 | 40.9 | 20.9 | False |
| Priority: high value, medium risk | 232 | 78 | 73.3 | 44.9 | 28.4 | True |
| Priority: mid value, high risk | 110 | 37 | 56.4 | 29.7 | 26.6 | True |

Subgroups are small and many were examined; do not act on a single subgroup result.
