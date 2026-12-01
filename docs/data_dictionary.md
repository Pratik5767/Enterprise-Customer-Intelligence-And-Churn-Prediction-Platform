# Data Dictionary

**Source:** IBM Sample Data Sets, "Telco Customer Churn" (a fictional telecom company with 7,043 customers
in California). Obtained from https://www.kaggle.com/datasets/blastchar/telco-customer-churn (also on
Hugging Face: scikit-learn/churn-prediction). Check the licence shown on the source page before redistributing.
The file is `data/raw/telco_churn.csv` and is not committed to the repository if the licence is unclear.

## Raw columns (21)
| Raw name | Stored as | Type | Meaning | Allowed values / notes |
|---|---|---|---|---|
| customerID | customer_id | text | Unique customer id | Format `1234-ABCDE`; must be unique |
| gender | gender | text | Customer gender | Male, Female. **Not used by the model**; monitored for bias only |
| SeniorCitizen | senior_citizen | text | Aged 65 or over | Raw 0/1, stored as No/Yes |
| Partner | partner | text | Has a partner | Yes, No |
| Dependents | dependents | text | Has dependents | Yes, No |
| tenure | tenure | integer | Months as a customer | 0 to 120 (Module 1 rejects values outside this) |
| PhoneService | phone_service | text | Has phone service | Yes, No |
| MultipleLines | multiple_lines | text | Has several phone lines | Yes, No, No phone service |
| InternetService | internet_service | text | Internet type | DSL, Fiber optic, No |
| OnlineSecurity | online_security | text | Has the add-on | Yes, No, No internet service |
| OnlineBackup | online_backup | text | Has the add-on | Yes, No, No internet service |
| DeviceProtection | device_protection | text | Has the add-on | Yes, No, No internet service |
| TechSupport | tech_support | text | Has the add-on | Yes, No, No internet service |
| StreamingTV | streaming_tv | text | Has the add-on | Yes, No, No internet service |
| StreamingMovies | streaming_movies | text | Has the add-on | Yes, No, No internet service |
| Contract | contract_type | text | Contract term | Month-to-month, One year, Two year |
| PaperlessBilling | paperless_billing | text | Uses paperless billing | Yes, No |
| PaymentMethod | payment_method | text | How the customer pays | Electronic check, Mailed check, Bank transfer (automatic), Credit card (automatic) |
| MonthlyCharges | monthly_charges | decimal | Current monthly bill | Greater than 0 |
| TotalCharges | total_charges | decimal | Total billed to date | 0 or more. 11 blanks for tenure-0 customers are repaired to 0 |
| Churn | churn | text | **Target.** Customer left | Yes, No |

## Derived columns
| Column | Where | Meaning |
|---|---|---|
| subscription_start | Module 1 | Snapshot date (2019-09-30) minus tenure x 30 days. **Approximation**: the dataset has no real dates |
| subscription_status | Module 1 | active / churned, derived from Churn. **Never a model input (leakage)** |
| is_outlier | Module 1 | Monthly or total charges outside 1.5 x IQR. Flagged, not removed |
| churn_flag | Module 2 | 1 if churned, else 0 |
| tenure_bucket | Module 2 | 0-12, 13-24, 25-48, 49-72, 73+ months |
| num_addons, num_services, charges_per_service | Module 3 | Service-usage features computed inside the model pipeline |

## Prediction and campaign fields
| Field | Meaning |
|---|---|
| probability | Calibrated estimate that the customer churns (0 to 1). A likelihood, not a decision |
| risk_level | Low / Medium / High, from configurable probability bands (`config/segmentation.json`) |
| value_tier | Low / Mid / High value, from quantiles of monthly charges |
| priority_segment, priority_rank | Risk x value matrix; rank 1 = review first |
| flagged_for_review | Probability at or above the cost- and capacity-based threshold from Module 3 |
| expected_revenue_at_risk | probability x monthly charges x 12 months |
| assignment (campaign) | treatment, or control (randomised holdout, never contacted) |

## Synthetic tables (generated independently of churn)
| Table | Contents |
|---|---|
| customer_usage | Monthly data_gb / call_minutes / streaming_hours, only for services the customer holds |
| billing_records | Up to 12 monthly rows; amount = monthly charges; status paid/late/failed (more late for electronic check) |
| support_interactions | Counts grow with tenure and fall with tech support; no churn information used |
All rows carry `is_synthetic = true`. They demonstrate the platform and must not be used to draw conclusions about churn.