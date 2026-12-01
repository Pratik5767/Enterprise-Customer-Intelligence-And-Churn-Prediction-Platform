# Customer Risk Segmentation Report (auto-generated numbers)

> A risk score is an estimate of likelihood, not a confirmed decision by the customer to leave. Scores are for human review and prioritisation only; they must not trigger automatic account actions.

## 1. Overview

- Customers scored (currently active): 5,174
- Model: Logistic Regression (baseline) (v1), scored on 2026-12-01
- Review threshold from Module 3: 0.46, which flags 659 customers (12.7%) for review
- A typical customer (median / most common training profile) has an estimated probability of 45.9%. Explanations compare each customer with that profile.
- Expected annual revenue at risk (probability x 12 months of charges): 827,177
- Risk bands (lower bounds): {'Low': 0.0, 'Medium': 0.3, 'High': 0.6}

## 2. Risk bands

| risk_level | customers | avg_probability | pct_high_risk | flagged | monthly_billing | revenue_at_risk | share_pct |
|---|---|---|---|---|---|---|---|
| Low | 3934 | 0.091 | 0.0 | 0 | 222698.0 | 265988.0 | 76.0 |
| Medium | 965 | 0.434 | 0.0 | 384 | 71435.0 | 375501.0 | 18.7 |
| High | 275 | 0.676 | 100.0 | 275 | 22852.0 | 185687.0 | 5.3 |

### Review flag vs risk band

The flag comes from Module 3's cost- and capacity-based threshold; bands are descriptive. If you want them to agree, set the High band's lower bound to the threshold in `config/segmentation.json`.

| risk_level | flagged | not flagged |
|---|---|---|
| Low | 0 | 3934 |
| Medium | 384 | 581 |
| High | 275 | 0 |

## 3. Priority segments (risk x value)

| priority_rank | priority_segment | customers | avg_probability | pct_high_risk | flagged | monthly_billing | revenue_at_risk | share_pct |
|---|---|---|---|---|---|---|---|---|
| 1 | Critical: high value, high risk | 90 | 0.685 | 100.0 | 90 | 8748.0 | 71852.0 | 1.7 |
| 2 | Priority: high value, medium risk | 310 | 0.441 | 0.0 | 132 | 30742.0 | 162159.0 | 6.0 |
| 2 | Priority: mid value, high risk | 147 | 0.673 | 100.0 | 147 | 11750.0 | 94937.0 | 2.8 |
| 3 | Standard: low value, high risk | 38 | 0.665 | 100.0 | 38 | 2354.0 | 18898.0 | 0.7 |
| 3 | Standard: mid value, medium risk | 279 | 0.455 | 0.0 | 146 | 22345.0 | 121910.0 | 5.4 |
| 4 | Healthy: low value, low risk | 2474 | 0.082 | 0.0 | 0 | 87577.0 | 93864.0 | 47.8 |
| 4 | Healthy: mid value, low risk | 669 | 0.086 | 0.0 | 0 | 53747.0 | 55774.0 | 12.9 |
| 4 | Monitor: low value, medium risk | 376 | 0.414 | 0.0 | 106 | 18348.0 | 91432.0 | 7.3 |
| 4 | Protect: high value, low risk | 791 | 0.12 | 0.0 | 0 | 81374.0 | 116351.0 | 15.3 |

The full list of **High value** customers at elevated risk is in `reports/segmentation/high_value_at_risk.csv` (400 customers).

## 4. By tenure

| tenure_segment | customers | avg_probability | pct_high_risk | flagged | monthly_billing | revenue_at_risk | share_pct |
|---|---|---|---|---|---|---|---|
| New (0-12 months) | 1149 | 0.341 | 16.2 | 348 | 53676.0 | 274990.0 | 22.2 |
| Developing (13-24 months) | 730 | 0.262 | 8.6 | 164 | 39748.0 | 164326.0 | 14.1 |
| Established (25-48 months) | 1269 | 0.178 | 2.0 | 130 | 77631.0 | 218802.0 | 24.5 |
| Loyal (49+ months) | 2026 | 0.075 | 0.0 | 17 | 145931.0 | 169059.0 | 39.2 |

## 5. By subscription type (contract)

| subscription_type | customers | avg_probability | pct_high_risk | flagged | monthly_billing | revenue_at_risk | share_pct |
|---|---|---|---|---|---|---|---|
| Month-to-month | 2220 | 0.348 | 12.4 | 655 | 136447.0 | 648345.0 | 42.9 |
| One year | 1307 | 0.106 | 0.0 | 4 | 81698.0 | 130988.0 | 25.3 |
| Two year | 1647 | 0.03 | 0.0 | 0 | 98841.0 | 47844.0 | 31.8 |

## 6. By spending (monthly-charge tier)

| value_tier | customers | avg_probability | pct_high_risk | flagged | monthly_billing | revenue_at_risk | share_pct |
|---|---|---|---|---|---|---|---|
| Low value | 2888 | 0.133 | 1.3 | 144 | 108280.0 | 204194.0 | 55.8 |
| Mid value | 1095 | 0.259 | 13.4 | 293 | 87841.0 | 272620.0 | 21.2 |
| High value | 1191 | 0.246 | 7.6 | 222 | 120865.0 | 350362.0 | 23.0 |

## 7. By service usage

| usage_band | customers | avg_probability | pct_high_risk | flagged | monthly_billing | revenue_at_risk | share_pct |
|---|---|---|---|---|---|---|---|
| Light (1-2 services) | 1810 | 0.143 | 4.6 | 164 | 50276.0 | 133509.0 | 35.0 |
| Moderate (3-4 services) | 1243 | 0.298 | 11.1 | 320 | 81281.0 | 321890.0 | 24.0 |
| Heavy (5+ services) | 2121 | 0.157 | 2.5 | 175 | 185429.0 | 371778.0 | 41.0 |

## 8. Top 15 customers to review first

| customer_id | churn_probability | risk_level | value_tier | monthly_charges | expected_revenue_at_risk | top_risk_factors_text |
|---|---|---|---|---|---|---|
| 5150-ITWWB | 0.83 | High | High value | 94.85 | 945.28 | Tenure (3 months) +18.0 pts; Other add-on services (2 of 4 active) +12.3 pts; Phone service (phone: Yes, multiple lines: Yes) +5.1 pts |
| 3292-PBZEJ | 0.698 | High | High value | 111.4 | 933.49 | Other add-on services (4 of 4 active) +19.3 pts; Tenure (11 months) +18.4 pts; Phone service (phone: Yes, multiple lines: Yes) +7.4 pts |
| 5956-YHHRX | 0.728 | High | High value | 104.35 | 912.23 | Other add-on services (4 of 4 active) +15.4 pts; Tenure (21 months) +12.1 pts; Phone service (phone: Yes, multiple lines: Yes) +7.0 pts |
| 8161-QYMTT | 0.794 | High | High value | 94.1 | 896.47 | Tenure (7 months) +17.6 pts; Other add-on services (2 of 4 active) +14.0 pts; Phone service (phone: Yes, multiple lines: Yes) +5.9 pts |
| 3320-VEOYC | 0.78 | High | High value | 95.6 | 894.93 | Other add-on services (2 of 4 active) +14.4 pts; Tenure (14 months) +13.3 pts; Phone service (phone: Yes, multiple lines: Yes) +6.1 pts |
| 6350-XFYGW | 0.784 | High | High value | 94.75 | 891.41 | Tenure (4 months) +19.9 pts; Other add-on services (3 of 4 active) +15.5 pts |
| 0365-BZUWY | 0.724 | High | High value | 102.55 | 890.34 | Other add-on services (4 of 4 active) +15.8 pts; Tenure (17 months) +14.0 pts; Phone service (phone: Yes, multiple lines: Yes) +7.1 pts |
| 6734-GMPVK | 0.704 | High | High value | 105.3 | 889.32 | Tenure (5 months) +22.0 pts; Other add-on services (4 of 4 active) +15.9 pts; Phone service (phone: Yes, multiple lines: Yes) +7.3 pts |
| 5995-SNNEW | 0.709 | High | High value | 104.45 | 889.04 | Other add-on services (4 of 4 active) +15.9 pts; Tenure (23 months) +9.8 pts; Phone service (phone: Yes, multiple lines: Yes) +7.3 pts |
| 7225-CBZPL | 0.772 | High | High value | 94.8 | 878.8 | Other add-on services (2 of 4 active) +14.7 pts; Tenure (17 months) +11.8 pts; Phone service (phone: Yes, multiple lines: Yes) +6.3 pts |
| 5935-FCCNB | 0.773 | High | High value | 94.2 | 873.8 | Other add-on services (2 of 4 active) +14.7 pts; Tenure (17 months) +12.0 pts; Phone service (phone: Yes, multiple lines: Yes) +6.3 pts |
| 7145-FEJWU | 0.689 | High | High value | 105.3 | 870.75 | Tenure (12 months) +18.0 pts; Other add-on services (4 of 4 active) +16.2 pts; Phone service (phone: Yes, multiple lines: Yes) +7.5 pts |
| 3452-GWUIN | 0.763 | High | High value | 94.95 | 869.25 | Other add-on services (2 of 4 active) +15.0 pts; Tenure (19 months) +10.9 pts; Phone service (phone: Yes, multiple lines: Yes) +6.5 pts |
| 7668-XCFYV | 0.782 | High | High value | 92.55 | 868.27 | Other add-on services (2 of 4 active) +14.5 pts; Tenure (17 months) +11.8 pts; Phone service (phone: Yes, multiple lines: Yes) +6.1 pts |
| 9094-AZPHK | 0.721 | High | High value | 100.15 | 866.74 | Tenure (15 months) +14.6 pts; Other add-on services (3 of 4 active) +14.3 pts; Phone service (phone: Yes, multiple lines: Yes) +7.1 pts |

## 9. Example explanations

- **5150-ITWWB** (probability 83%) | raising risk: Tenure (3 months) +18.0 pts; Other add-on services (2 of 4 active) +12.3 pts; Phone service (phone: Yes, multiple lines: Yes) +5.1 pts | lowering risk: Monthly charges (94.85) -5.6 pts
- **3292-PBZEJ** (probability 70%) | raising risk: Other add-on services (4 of 4 active) +19.3 pts; Tenure (11 months) +18.4 pts; Phone service (phone: Yes, multiple lines: Yes) +7.4 pts | lowering risk: Monthly charges (111.40) -14.3 pts; Tech support / online security (tech support: Yes, online security: No) -4.8 pts
- **5956-YHHRX** (probability 73%) | raising risk: Other add-on services (4 of 4 active) +15.4 pts; Tenure (21 months) +12.1 pts; Phone service (phone: Yes, multiple lines: Yes) +7.0 pts | lowering risk: Monthly charges (104.35) -11.3 pts

## 10. Fairness check on the segments

Compare how often each group lands in the high band or on the review list. Large gaps need investigation.

| group | value | customers | avg_probability | pct_high_risk | pct_flagged |
|---|---|---|---|---|---|
| gender | Female | 2549 | 0.186 | 5.5 | 13.0 |
| gender | Male | 2625 | 0.186 | 5.1 | 12.5 |
| senior_citizen | No | 4508 | 0.168 | 3.9 | 10.4 |
| senior_citizen | Yes | 666 | 0.303 | 15.2 | 28.4 |

## 11. How to read the explanations

- Each effect is the change in the model's estimate (percentage points) when that group of fields is replaced by the typical customer's values. Positive = raises this customer's risk.
- Effects are one at a time and do not add up exactly, because factors interact.
- They describe what the model learned. They are not proof that changing a factor would change behaviour.
- Senior-citizen status is used by the model but deliberately not displayed as a reason.