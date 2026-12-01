# Model Comparison & Evaluation Report (v1, auto-generated numbers)

## 1. Churn definition and prediction point

Churn = 1 if the customer left the company during the observation window (original `Churn` column = 'Yes'); 0 if they were still subscribed. The model is meant to score a currently active customer, using only account information known at scoring time (contract, services, billing, tenure so far), to estimate the chance they leave in the next billing period. Dataset caveat: this is a single snapshot, so for customers who already left, tenure and total charges describe the account at the moment they left.

## 2. Data split

- Training set: 5,634 customers (26.5% churn)
- Test set (used once, at the end): 1,409 customers (26.5% churn)
- Stratified split with a fixed random seed; one row per customer, so no customer is in both sets.

## 3. Model comparison (5-fold cross-validation on the training set)

| model | roc_auc_mean | pr_auc_mean | precision_mean | recall_mean | f1_mean | fit_seconds |
|---|---|---|---|---|---|---|
| Logistic Regression (baseline) | 0.8459 | 0.6602 | 0.5181 | 0.8013 | 0.6291 | 0.08 |
| Random Forest | 0.846 | 0.6584 | 0.5418 | 0.7532 | 0.6301 | 1.05 |
| Gradient Boosting | 0.8445 | 0.6603 | 0.5314 | 0.7719 | 0.6294 | 0.95 |

**Selected: Logistic Regression (baseline).** Gradient Boosting scored highest but beat the baseline by less than 0.01 PR-AUC, so the simpler, more explainable baseline was kept.

## 4. Threshold selection

Assumptions (placeholders, editable in `src/ml/settings.py`): customer value = monthly charges x 12 months; one outreach costs 30.0; an offer retains 25% of would-be churners; the team can contact at most 25% of customers per cycle.

**Chosen threshold: 0.46**, the highest net benefit on out-of-fold predictions that does not exceed team capacity.

Sensitivity of the chosen threshold to the cost assumptions:

| contact_cost | success_rate | chosen_threshold |
|---|---|---|
| 15.0 | 0.15 | 0.46 |
| 15.0 | 0.25 | 0.46 |
| 15.0 | 0.4 | 0.46 |
| 30.0 | 0.15 | 0.46 |
| 30.0 | 0.25 | 0.46 |
| 30.0 | 0.4 | 0.46 |
| 60.0 | 0.15 | 0.47 |
| 60.0 | 0.25 | 0.46 |
| 60.0 | 0.4 | 0.46 |

## 5. Test-set performance (final calibrated model)

| setting | threshold | roc_auc | pr_auc | brier | precision | recall | f1 | tn | fp | fn | tp |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chosen threshold | 0.46 | 0.842 | 0.633 | 0.138 | 0.607 | 0.599 | 0.603 | 890 | 145 | 150 | 224 |
| default 0.5 | 0.5 | 0.842 | 0.633 | 0.138 | 0.668 | 0.553 | 0.605 | 932 | 103 | 167 | 207 |

### What the errors mean in business terms (test set, using the assumptions above)

- **False negatives (missed churners): 150** customers, about 115,145 of 12-month revenue that was never targeted.
- **False positives (unnecessary outreach): 145** customers, about 4,350 of wasted outreach cost.
- Expected campaign result: revenue saved 52,858 minus campaign cost 11,070 = **net benefit 41,788**. Contacting the same number of customers at random would give about 10,312.

## 6. Subgroup check (potential bias)

Large gaps in recall or flagged rate between groups need investigation.

| group | value | customers | actual_churn_pct | flagged_pct | recall_pct | precision_pct |
|---|---|---|---|---|---|---|
| gender | Male | 722 | 25.1 | 26.9 | 63.5 | 59.3 |
| gender | Female | 687 | 28.1 | 25.5 | 56.5 | 62.3 |
| senior_citizen | No | 1187 | 23.3 | 22.2 | 55.8 | 58.6 |
| senior_citizen | Yes | 222 | 44.1 | 47.7 | 71.4 | 66.0 |

## 7. What the model relies on

Permutation importance on the test set (association with the model's predictions, not proof of cause):

| feature | importance_mean | importance_std |
|---|---|---|
| tenure | 0.224 | 0.0085 |
| internet_service | 0.0711 | 0.0154 |
| monthly_charges | 0.0626 | 0.0145 |
| contract_type | 0.0487 | 0.0056 |
| total_charges | 0.0236 | 0.0092 |
| streaming_movies | 0.0124 | 0.0095 |
| tech_support | 0.0119 | 0.0048 |
| online_security | 0.0098 | 0.004 |
| paperless_billing | 0.0066 | 0.0071 |
| payment_method | 0.0054 | 0.0082 |

Baseline logistic regression, largest effects (odds ratio above 1 raises churn odds):

| feature | coefficient | odds_ratio |
|---|---|---|
| tenure | -1.161 | 0.313 |
| monthly_charges | -0.792 | 0.453 |
| contract_type_Two year | -0.787 | 0.455 |
| internet_service_Fiber optic | 0.696 | 2.006 |
| contract_type_Month-to-month | 0.671 | 1.956 |
| internet_service_DSL | -0.648 | 0.523 |
| total_charges | 0.499 | 1.647 |
| paperless_billing_No | -0.258 | 0.772 |
| num_services | 0.254 | 1.29 |
| online_security_No | 0.253 | 1.288 |
| payment_method_Electronic check | 0.244 | 1.276 |
| internet_service_No | -0.229 | 0.796 |

## 8. Limitations

See `reports/model_limitations.md` (written by hand).