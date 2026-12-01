# Validation on Unseen Customers

Model Logistic Regression (baseline) (v1), trained 2026-12-01. 1,409 held-out customers that were never used for fitting, calibration or choosing the threshold (26.5% churned).

## Discrimination and calibration

| measure | value | 95% bootstrap interval |
|---|---|---|
| ROC-AUC | 0.842 | 0.821 to 0.865 |
| PR-AUC | 0.633 | 0.585 to 0.688 |
| Brier score (lower is better) | 0.138 |  |
| Mean predicted vs actual churn | 0.268 vs 0.265 |  |

## At the review threshold (0.46)

| measure | value |
|---|---|
| Precision | 0.61 |
| Recall | 0.60 |
| F1 | 0.60 |
| Contacted | 369 (26.2%) |
| False alarms | 145 |
| Missed churners | 150 |
| Net benefit (placeholder cost assumptions) | 41,788 |

## Does a higher score mean more churn? (deciles, highest risk first)

| decile | customers | mean_predicted | actual_churn_rate |
|---|---|---|---|
| 10.0 | 141.0 | 0.716 | 0.759 |
| 9.0 | 141.0 | 0.589 | 0.574 |
| 8.0 | 141.0 | 0.471 | 0.39 |
| 7.0 | 141.0 | 0.347 | 0.333 |
| 6.0 | 140.0 | 0.235 | 0.243 |
| 5.0 | 141.0 | 0.156 | 0.184 |
| 4.0 | 141.0 | 0.089 | 0.106 |
| 3.0 | 141.0 | 0.047 | 0.043 |
| 2.0 | 141.0 | 0.022 | 0.014 |
| 1.0 | 141.0 | 0.006 | 0.007 |

Lift: the riskiest 10% churn at 2.9x the average rate and the riskiest 20% at 2.5x.

## Reproducibility check

- Recomputed ROC-AUC matches the value saved at training time: **yes**

## What this does and does not show

- The split is random, not by date, so this tests performance on different customers from the same period, not on future customers. Re-validate on a later period before trusting the model over time.
- Intervals show sampling uncertainty from the test-set size only.
- Business figures use placeholder costs, not measured ones.