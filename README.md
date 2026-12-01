# Enterprise Customer Intelligence & Churn Prediction Platform

An end-to-end Python application that analyses customer behaviour, predicts which active customers are at
elevated risk of leaving, and supports retention teams with segmentation, campaign tracking, an executive
dashboard and a REST API.

> **Responsible use.** A risk score is a *likelihood*, not a confirmed decision by the customer to leave.
> Scores support human review and must not trigger automatic account actions.

## What it does
| Module | What you get |
|---|---|
| 1. Ingestion & quality | CSV/API import, 20+ validation rules, rejected-record report, data-quality summary, relational storage |
| 2. Behaviour EDA | Churn by contract, tenure, payment, services; confidence intervals; correlation; findings without causal claims |
| 3. Prediction engine | Leakage-safe pipeline, baseline + Random Forest + Gradient Boosting, calibration, cost- and capacity-based threshold |
| 4. Risk segmentation | Configurable risk bands, value tiers, priority matrix, per-customer factors, append-only prediction history |
| 5. Retention campaigns | Randomised holdout, rep assignment, outreach log, costs, retention comparison with careful wording |
| 6. Executive reporting | Dashboard, executive summary, customer reports, filtered CSV exports, risk trend |
| API | FastAPI service, API-key roles, consistent response envelope, OpenAPI docs |

## Architecture
```mermaid
flowchart LR
    CSV[CSV file / API source] --> ING[Module 1<br/>validate + clean]
    ING -->|valid rows| DB[(PostgreSQL / SQLite)]
    ING -->|rejected rows| REJ[rejected_records.csv]
    DB --> EDA[Module 2: EDA]
    DB --> ML[Module 3: train + calibrate]
    ML --> ART[(models/*.joblib + metadata)]
    ART --> SEG[Module 4: score + segment + explain]
    SEG -->|append-only| DB
    DB --> CAMP[Module 5: campaigns + holdout]
    DB --> REP[Module 6: dashboard + reports]
    DB --> API[FastAPI service]
    ART --> API
    API --> USERS[Retention teams / dashboards]
```

```mermaid
erDiagram
    CUSTOMERS ||--o{ CUSTOMER_USAGE : has
    CUSTOMERS ||--o{ BILLING_RECORDS : billed
    CUSTOMERS ||--o{ SUPPORT_INTERACTIONS : contacts
    CUSTOMERS ||--o{ CHURN_PREDICTIONS : scored
    CUSTOMERS ||--o{ CAMPAIGN_ACTIVITIES : enrolled
    RETENTION_CAMPAIGNS ||--o{ CAMPAIGN_ACTIVITIES : contains
    CHURN_PREDICTIONS ||--o{ CAMPAIGN_ACTIVITIES : "snapshot at enrolment"
    MODEL_EXPERIMENTS
```
Full schema: `docs/schema_postgresql.sql`, `docs/schema_sqlite.sql`. Sample rows: `data/sample/`.

## Tech stack
Python 3.11 | Pandas, NumPy, SciPy | Scikit-learn | Plotly | FastAPI + Pydantic v2 | PostgreSQL (SQLite for development) |
SQLAlchemy 2 | Joblib | Pytest | Git/GitHub

## Dataset
IBM Telco Customer Churn sample (fictional, 7,043 customers), from Kaggle. Source, licence note and the full
**data dictionary** are in [`docs/data_dictionary.md`](docs/data_dictionary.md). Usage, billing and support
tables are **synthetic**, generated independently of churn, and flagged `is_synthetic`.

## Installation
```bash
git clone https://github.com/Pratik5767/Enterprise-Customer-Intelligence-And-Churn-Prediction-Platform.git 
cd Enterprise-Customer-Intelligence-And-Churn-Prediction-Platform
python -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
# put the dataset at data/raw/telco_churn.csv (see the data dictionary for the source)
```

## Run everything (about <N> minutes)
```bash
python scripts/run_all.py            # ingest, EDA, train, score, validate, reports, tests
uvicorn src.api.main:app --reload    # then open http://127.0.0.1:8000/docs
```
Or step by step:
| Step | Command |
|---|---|
| Load + validate data | `python -m src.ingestion.pipeline` |
| EDA | `python -m src.analysis.run_eda` |
| Train + compare models | `python -m src.ml.train` |
| Synthetic usage/billing/support | `python -m src.db.synthetic` |
| Score + segment + store history | `python -m src.ml.segment_run` |
| Validate on unseen customers | `python -m src.ml.validate_unseen` |
| Synthetic campaign demo | `python -m src.campaigns.demo` (remove with `--cleanup`) |
| Executive dashboard + reports | `python -m src.reporting.build` |
| Tests | `pytest -v` |

PostgreSQL: `export DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/churn_db`, then run the
same commands. Docker: see `docker-compose.yml` and `.env.example`.

## API
Authentication: header `X-API-Key`. Roles: **viewer** (read), **analyst** (predict, campaigns, customer-level
reports), **admin** (import, close campaigns). Development keys (`dev-viewer-key`, `dev-analyst-key`,
`dev-admin-key`) exist only when `API_KEYS` is unset. **Set your own keys for any shared deployment.**
Every response: `{"status", "data", "error", "meta"}`.

| Method | Endpoint | Purpose | Role |
|---|---|---|---|
| POST | `/api/customers/import` | Import customer records (CSV, `?dry_run=true`) | admin |
| GET | `/api/customers` | List/filter customers | viewer |
| GET | `/api/customers/{id}` | Customer profile, risk, factors, history | viewer |
| POST | `/api/predictions/churn` | Churn prediction (stored customer or what-if) | analyst |
| GET | `/api/predictions/history` | Stored prediction history | viewer |
| GET | `/api/analytics/churn-summary` | Churn, risk and revenue-at-risk metrics | viewer |
| POST | `/api/campaigns` | Create a campaign (randomised holdout) | analyst |
| POST | `/api/campaigns/{id}/activities` | Assign follow-up activities | analyst |
| PATCH | `/api/activities/{id}` | Update follow-up status / outcome | analyst |
| GET | `/api/reports/retention` | Risk report (JSON/CSV) or campaign results | analyst |

## Method summary
- **Churn definition:** <copy from reports/model_report.md, section 1>. Leakage columns (`churn`, `subscription_status`) are excluded; gender is not a model input.
- **Split:** stratified 80/20, fixed seed; the test set is used once.
- **Models (5-fold CV PR-AUC):** logistic regression <x.xxx>, random forest <x.xxx>, gradient boosting <x.xxx>. Selected: <model> (<reason>).
- **Held-out test:** ROC-AUC <x.xxx> (95% CI <a-b>), PR-AUC <x.xxx>, Brier <x.xxx>; at the review threshold <t>: precision <x.xx>, recall <x.xx>. See `reports/unseen_validation.md`.
- **Threshold:** chosen from expected net benefit under a retention-team capacity limit, using placeholder costs (`src/ml/settings.py`).
- **Campaign evidence:** a random holdout is withheld from every campaign; results are measured as assigned vs held-out, and the report words its conclusion according to what the data supports.

## Results at a glance
<paste the "At a glance" paragraph from reports/executive_summary.md>

## Screenshots
| | |
|---|---|
| ![Swagger UI](docs/screenshots/01_swagger.png) | ![Prediction response](docs/screenshots/02_prediction.png) |
| ![Executive dashboard](docs/screenshots/03_dashboard_top.png) | ![Risk and revenue](docs/screenshots/04_dashboard_risk.png) |
| ![EDA: churn by contract and tenure](docs/screenshots/05_eda.png) | ![Model comparison and calibration](docs/screenshots/06_model.png) |
| ![Segmentation report](docs/screenshots/07_segmentation.png) | ![Campaign report](docs/screenshots/08_campaign.png) |
| ![Tests passing](docs/screenshots/09_tests.png) | |

## Project structure
```
src/ingestion  src/analysis  src/ml  src/campaigns  src/reporting  src/api  src/db
tests/  docs/  config/  models/  reports/  data/  scripts/
```

## Testing
`pytest -v` runs <N> tests: data validation, EDA statistics, model pipeline and leakage guards, segmentation,
campaign rules, reporting, API behaviour (auth, validation, errors, workflows) and validation on unseen customers.
Coverage: <NN>% (`pytest --cov=src`). Tests that need a trained model skip with a clear message if you have not trained one.

## Known limitations
- **Single snapshot, no churn dates.** "Churn rate" means the share of customers in the file who already left. Observed churn cannot be tracked over time; the trend shown is predicted risk across scoring runs.
- **Random split, not time-based.** Held-out results show performance on different customers from the same period, not on future customers.
- **In-sample scores.** Most active customers were in the training data, so their batch scores are somewhat optimistic. Honest metrics come from the held-out test set.
- **Associations, not causes.** EDA, feature effects and segment differences describe the data; none shows what would happen if a customer's contract or price changed.
- **Placeholder business assumptions.** Outreach cost, offer success rate, capacity and the 12-month value horizon are assumptions, not measured values; the threshold-sensitivity table shows how much they matter.
- **Synthetic data.** Usage, billing and support rows are simulated independently of churn; the demo campaign and demo history are simulated and labelled. Their results are not evidence of any real effect. Support/complaint effects on churn could not be studied (`tech_support` is only a proxy).
- **Derived dates.** `subscription_start` is computed from tenure; for churned customers, tenure and total charges describe the account at exit.
- **Sample dataset.** A fictional US telecom sample of about 7,000 customers: findings may not generalise, and subgroup estimates are noisy.
- **Fairness.** Gender is excluded and monitored; age (`senior_citizen`) is used by the model but hidden from rep-facing explanations, and needs a policy decision before production. Excluding an attribute does not remove all bias, because other features can act as proxies.
- **Security.** API keys are simple shared secrets (no rotation, no per-user audit, no rate limiting, no CORS configuration). Use HTTPS and a secrets manager in production. Exports contain customer-level data.
- **Operations.** The model is not retrained automatically; calibration can drift as behaviour changes.

## Credits
Dataset: IBM Sample Data Sets (via Kaggle). Built as the Week 3 project of the Python Development Internship.