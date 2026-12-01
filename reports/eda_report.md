# EDA Report (auto-generated numbers)

Dataset: 7,043 validated customers. Overall churn rate: **26.5%** (1,869 churned, 5,174 retained).

> Everything below is an **observed association**. Nothing here proves that one factor causes churn.

## 1. Churn by segment

### contract_type
Within **contract_type**, observed churn ranges from 2.8% (Two year, n=1,695) to 42.7% (Month-to-month, n=3,875).

| contract_type | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| Month-to-month | 3875 | 1655 | 42.7 | 41.2 | 44.3 |
| One year | 1473 | 166 | 11.3 | 9.8 | 13.0 |
| Two year | 1695 | 48 | 2.8 | 2.1 | 3.7 |

### tenure_bucket
Within **tenure_bucket**, observed churn ranges from 9.5% (49-72, n=2,239) to 47.4% (0-12, n=2,186).

| tenure_bucket | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| 0-12 | 2186 | 1037 | 47.4 | 45.4 | 49.5 |
| 13-24 | 1024 | 294 | 28.7 | 26.0 | 31.6 |
| 25-48 | 1594 | 325 | 20.4 | 18.5 | 22.4 |
| 49-72 | 2239 | 213 | 9.5 | 8.4 | 10.8 |

### payment_method
Within **payment_method**, observed churn ranges from 15.2% (Credit card (automatic), n=1,522) to 45.3% (Electronic check, n=2,365).

| payment_method | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| Bank transfer (automatic) | 1544 | 258 | 16.7 | 14.9 | 18.7 |
| Credit card (automatic) | 1522 | 232 | 15.2 | 13.5 | 17.1 |
| Electronic check | 2365 | 1071 | 45.3 | 43.3 | 47.3 |
| Mailed check | 1612 | 308 | 19.1 | 17.3 | 21.1 |

### internet_service
Within **internet_service**, observed churn ranges from 7.4% (No, n=1,526) to 41.9% (Fiber optic, n=3,096).

| internet_service | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| DSL | 2421 | 459 | 19.0 | 17.4 | 20.6 |
| Fiber optic | 3096 | 1297 | 41.9 | 40.2 | 43.6 |
| No | 1526 | 113 | 7.4 | 6.2 | 8.8 |

### paperless_billing
Within **paperless_billing**, observed churn ranges from 16.3% (No, n=2,872) to 33.6% (Yes, n=4,171).

| paperless_billing | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| No | 2872 | 469 | 16.3 | 15.0 | 17.7 |
| Yes | 4171 | 1400 | 33.6 | 32.1 | 35.0 |

### senior_citizen
Within **senior_citizen**, observed churn ranges from 23.6% (No, n=5,901) to 41.7% (Yes, n=1,142).

| senior_citizen | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| No | 5901 | 1393 | 23.6 | 22.5 | 24.7 |
| Yes | 1142 | 476 | 41.7 | 38.9 | 44.6 |

### partner
Within **partner**, observed churn ranges from 19.7% (Yes, n=3,402) to 33.0% (No, n=3,641).

| partner | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| No | 3641 | 1200 | 33.0 | 31.4 | 34.5 |
| Yes | 3402 | 669 | 19.7 | 18.4 | 21.0 |

### dependents
Within **dependents**, observed churn ranges from 15.5% (Yes, n=2,110) to 31.3% (No, n=4,933).

| dependents | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| No | 4933 | 1543 | 31.3 | 30.0 | 32.6 |
| Yes | 2110 | 326 | 15.5 | 14.0 | 17.1 |

### gender
Within **gender**, observed churn ranges from 26.2% (Male, n=3,555) to 26.9% (Female, n=3,488).

| gender | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| Female | 3488 | 939 | 26.9 | 25.5 | 28.4 |
| Male | 3555 | 930 | 26.2 | 24.7 | 27.6 |

### tech_support
Within **tech_support**, observed churn ranges from 7.4% (No internet service, n=1,526) to 41.6% (No, n=3,473).

| tech_support | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| No | 3473 | 1446 | 41.6 | 40.0 | 43.3 |
| No internet service | 1526 | 113 | 7.4 | 6.2 | 8.8 |
| Yes | 2044 | 310 | 15.2 | 13.7 | 16.8 |

### online_security
Within **online_security**, observed churn ranges from 7.4% (No internet service, n=1,526) to 41.8% (No, n=3,498).

| online_security | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| No | 3498 | 1461 | 41.8 | 40.1 | 43.4 |
| No internet service | 1526 | 113 | 7.4 | 6.2 | 8.8 |
| Yes | 2019 | 295 | 14.6 | 13.1 | 16.2 |

### monthly_charge_band
Within **monthly_charge_band**, observed churn ranges from 11.2% (Q1 (lowest), n=1,762) to 37.5% (Q3, n=1,757).

| monthly_charge_band | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| Q1 (lowest) | 1762 | 198 | 11.2 | 9.8 | 12.8 |
| Q2 | 1766 | 434 | 24.6 | 22.6 | 26.6 |
| Q3 | 1757 | 659 | 37.5 | 35.3 | 39.8 |
| Q4 (highest) | 1758 | 578 | 32.9 | 30.7 | 35.1 |

## 2. Service usage (internet customers only)
Customers without internet have no add-ons by definition, so they are excluded here.

| num_addons | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| 0.0 | 693.0 | 362.0 | 52.2 | 48.5 | 55.9 |
| 1.0 | 966.0 | 442.0 | 45.8 | 42.6 | 48.9 |
| 2.0 | 1033.0 | 370.0 | 35.8 | 33.0 | 38.8 |
| 3.0 | 1118.0 | 306.0 | 27.4 | 24.8 | 30.1 |
| 4.0 | 852.0 | 190.0 | 22.3 | 19.6 | 25.2 |
| 5.0 | 571.0 | 71.0 | 12.4 | 10.0 | 15.4 |
| 6.0 | 284.0 | 15.0 | 5.3 | 3.2 | 8.5 |

## 3. Payment method within month-to-month contracts only
Controls for contract type, so any remaining difference is not just a contract effect.

| payment_method | customers | churned | churn_rate_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| Bank transfer (automatic) | 589 | 201 | 34.1 | 30.4 | 38.0 |
| Credit card (automatic) | 543 | 178 | 32.8 | 29.0 | 36.8 |
| Electronic check | 1850 | 994 | 53.7 | 51.5 | 56.0 |
| Mailed check | 893 | 282 | 31.6 | 28.6 | 34.7 |

## 4. Numeric features: churned vs retained

| feature | churned_mean | retained_mean | churned_median | retained_median |
|---|---|---|---|---|
| tenure | 18.0 | 37.6 | 10.0 | 38.0 |
| monthly_charges | 74.4 | 61.3 | 79.6 | 64.4 |
| total_charges | 1531.8 | 2549.9 | 703.6 | 1679.5 |
| num_services | 3.6 | 3.8 | 3.0 | 4.0 |

## 5. Monthly charges linked to churned customers

- Total monthly charges (all customers): 456,116.6
- Monthly charges of churned customers: 139,130.85 (30.5% of the total)

## 6. Strength of association with churn

| feature | cramers_v | p_value | strength |
|---|---|---|---|
| contract_type | 0.41 | 5.86e-258 | strong |
| tenure_bucket | 0.349 | 2.94e-185 | strong |
| online_security | 0.347 | 2.66e-185 | strong |
| tech_support | 0.343 | 1.44e-180 | strong |
| internet_service | 0.322 | 9.57e-160 | strong |
| payment_method | 0.303 | 3.68e-140 | strong |
| monthly_charge_band | 0.226 | 1.14e-77 | moderate |
| paperless_billing | 0.192 | 2.61e-58 | moderate |
| dependents | 0.164 | 3.28e-43 | moderate |
| senior_citizen | 0.151 | 9.48e-37 | moderate |
| partner | 0.15 | 1.52e-36 | moderate |
| gender | 0.009 | 4.70e-01 | weak |
