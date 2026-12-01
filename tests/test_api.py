import io
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.deps import get_db
from src.api.main import app
from src.api.schemas import ActivityUpdate, CustomerFeatures, PredictionRequest
from src.api.security import ROLE_LEVEL
from src.api.utils import to_jsonable
from src.db.models import ChurnPrediction, Customer
from src.db.session import Base
from src.ml.settings import MODEL_VERSION, MODELS_DIR



MODEL_READY = (
    (MODELS_DIR / f"churn_pipeline_{MODEL_VERSION}.joblib").exists()
    and 
    (MODELS_DIR / f"segmentation_cutoffs_{MODEL_VERSION}.json").exists()
)

FEATURES = {"tenure": 5, "monthly_charges": 70.0, "total_charges": 350.0, "senior_citizen": "No",
            "partner": "No", "dependents": "No", "phone_service": "Yes", "multiple_lines": "No",
            "internet_service": "DSL", "online_security": "No", "online_backup": "No",
            "device_protection": "No", "tech_support": "No", "streaming_tv": "No", "streaming_movies": "No",
            "contract_type": "Month-to-month", "paperless_billing": "Yes", "payment_method": "Mailed check"}

CUSTOMER = {**FEATURES, "gender": "Male", "subscription_start": date(2030, 1, 1),
            "subscription_status": "active", "is_outlier": False}

CONTRACTS = ["Month-to-month", "One year", "Two year"]

RAW_ROW = {"customerID": "7590-VHVEG", "gender": "Female", "SeniorCitizen": "0", "Partner": "Yes",
           "Dependents": "No", "tenure": "1", "PhoneService": "No", "MultipleLines": "No phone service",
           "InternetService": "DSL", "OnlineSecurity": "No", "OnlineBackup": "Yes", "DeviceProtection": "No",
           "TechSupport": "No", "StreamingTV": "No", "StreamingMovies": "No", "Contract": "Month-to-month",
           "PaperlessBilling": "Yes", "PaymentMethod": "Electronic check", "MonthlyCharges": "29.85",
           "TotalCharges": "29.85", "Churn": "No"}


def H(role):
    return {"X-API-Key": f"{role}-key"}


def seed(db):
    """70 customers (60 active, 10 churned) and a batch prediction for each active one."""
    
    now = datetime.now(timezone.utc)
    for i in range(70):
        db.add(Customer(customer_id=f"{i:04d}-ABCDE",
                        **{**CUSTOMER, "subscription_status": "active" if i < 60 else "churned",
                           "contract_type": CONTRACTS[i % 3], "tenure": 1 + i, "monthly_charges": 40.0 + i}))
    db.flush()
    for i in range(60):
        high = i % 2 == 0
        db.add(ChurnPrediction(
            customer_id=f"{i:04d}-ABCDE", batch_id="batch-test", source="batch", model_version="v1",
            probability=0.8 if high else 0.4, threshold=0.5, flagged_for_review=high,
            risk_level="High" if high else "Medium", value_tier="High value" if high else "Mid value",
            priority_segment="Critical: high value, high risk" if high else "Standard: mid value, medium risk",
            priority_rank=1 if high else 3, top_risk_factors=[], top_protective_factors=[],
            prediction_date=now))
    db.commit()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("API_KEYS", "viewer-key:viewer,analyst-key:analyst,admin-key:admin")
    engine = create_engine(f"sqlite:///{tmp_path / 'api_test.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    def override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    with Session() as db:
        seed(db)
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()
    engine.dispose()


# unit tests (no server)
def test_to_jsonable_removes_nan_and_numpy_types():
    out = to_jsonable({"a": np.float64("nan"), "b": np.int64(3), "c": pd.NaT,
                       "d": pd.Timestamp("2030-01-01", tz="UTC"), "e": [np.bool_(True)]})
    assert out == {"a": None, "b": 3, "c": None, "d": "2030-01-01T00:00:00+00:00", "e": [True]}


def test_role_hierarchy():
    assert ROLE_LEVEL["viewer"] < ROLE_LEVEL["analyst"] < ROLE_LEVEL["admin"]


def test_customer_schema_rejects_bad_input():
    CustomerFeatures(**FEATURES)                                                    # the baseline is valid
    with pytest.raises(ValidationError):
        CustomerFeatures(**{**FEATURES, "tenure": -1})
    with pytest.raises(ValidationError):
        CustomerFeatures(**{**FEATURES, "contract_type": "Weekly"})
    with pytest.raises(ValidationError):                                            # unknown field (typos, gender)
        CustomerFeatures(**{**FEATURES, "gender": "Male"})
    with pytest.raises(ValidationError):                                            # no internet but an add-on
        CustomerFeatures(**{**FEATURES, "internet_service": "No", "online_security": "Yes"})
    with pytest.raises(ValidationError):                                            # no phone but multiple lines
        CustomerFeatures(**{**FEATURES, "phone_service": "No", "multiple_lines": "Yes"})


def test_prediction_request_needs_exactly_one_input():
    with pytest.raises(ValidationError):
        PredictionRequest()
    with pytest.raises(ValidationError):
        PredictionRequest(customer_id="0001-ABCDE", customer=FEATURES)
    with pytest.raises(ValidationError):
        PredictionRequest(customer_id="not-an-id")


def test_activity_update_allows_exactly_one_action():
    ActivityUpdate(reached=True, outcome="accepted_offer")
    with pytest.raises(ValidationError):
        ActivityUpdate()                                                            # no action
    with pytest.raises(ValidationError):
        ActivityUpdate(reached=True, outcome="accepted_offer", assigned_to="rep1")  # two actions
    with pytest.raises(ValidationError):
        ActivityUpdate(reached=True)                                                # reached needs an outcome


# system, auth, envelope
def test_health_is_open_and_reports_database(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["data"]["database"] == "ok"


def test_authentication_and_roles(client):
    r = client.get("/api/customers")
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    assert client.get("/api/customers", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/api/customers", headers=H("viewer")).status_code == 200
    r = client.post("/api/predictions/churn", json={"customer_id": "0000-ABCDE"}, headers=H("viewer"))
    assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"


def test_every_response_uses_the_same_envelope(client):
    ok_body = client.get("/api/customers?limit=1", headers=H("viewer")).json()
    err_body = client.get("/api/customers/9999-ZZZZZ", headers=H("viewer")).json()
    assert set(ok_body) == set(err_body) == {"status", "data", "error", "meta"}
    assert ok_body["status"] == "success" and ok_body["error"] is None
    assert err_body["status"] == "error" and err_body["data"] is None and err_body["error"]["message"]


def test_unknown_route_returns_json_404(client):
    r = client.get("/api/nope", headers=H("viewer"))
    assert r.status_code == 404 and r.json()["status"] == "error"


# customers
def test_list_customers_filters_and_pagination(client):
    r = client.get("/api/customers?limit=10&offset=5", headers=H("viewer")).json()
    assert len(r["data"]) == 10 and r["meta"] == {"total": 70, "limit": 10, "offset": 5}
    assert client.get("/api/customers?status=active", headers=H("viewer")).json()["meta"]["total"] == 60
    two_year = client.get("/api/customers?contract_type=Two year&limit=500", headers=H("viewer")).json()
    assert two_year["meta"]["total"] > 0 and all(c["contract_type"] == "Two year" for c in two_year["data"])
    high = client.get("/api/customers?risk_level=High&limit=500", headers=H("viewer")).json()
    assert high["meta"]["total"] == 30
    assert all(c["latest_prediction"]["risk_level"] == "High" for c in high["data"])


def test_list_customers_rejects_invalid_filters(client):
    assert client.get("/api/customers?contract_type=Weekly", headers=H("viewer")).status_code == 422
    assert client.get("/api/customers?limit=0", headers=H("viewer")).status_code == 422
    r = client.get("/api/customers?risk_level=Hihg", headers=H("viewer"))
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_filter"


def test_customer_detail_found_missing_and_malformed(client):
    r = client.get("/api/customers/0000-ABCDE", headers=H("viewer"))
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["profile"]["status"] == "active" and data["latest"]["risk_level"] == "High"
    assert "not a confirmed decision" in data["notice"]
    assert client.get("/api/customers/9999-ZZZZZ", headers=H("viewer")).status_code == 404
    assert client.get("/api/customers/garbage", headers=H("viewer")).status_code == 422


def csv_bytes(rows) -> bytes:
    return pd.DataFrame(rows).to_csv(index=False).encode()


def test_import_validates_rows_and_upserts(client):
    rows = [RAW_ROW, {**RAW_ROW, "customerID": "5575-GNVDE"}, {**RAW_ROW, "customerID": "3668-QPYBK", "tenure": "-3"}]
    files = lambda: {"file": ("customers.csv", csv_bytes(rows), "text/csv")}

    dry = client.post("/api/customers/import?dry_run=true", files=files(), headers=H("admin")).json()["data"]
    assert (dry["received"], dry["valid"], dry["rejected"], dry["inserted"]) == (3, 2, 1, 2)
    assert client.get("/api/customers/7590-VHVEG", headers=H("viewer")).status_code == 404   # dry run stored nothing

    real = client.post("/api/customers/import", files=files(), headers=H("admin")).json()["data"]
    assert real["inserted"] == 2 and "invalid_tenure" in real["rejection_reasons"]
    assert client.get("/api/customers/7590-VHVEG", headers=H("viewer")).status_code == 200
    again = client.post("/api/customers/import", files=files(), headers=H("admin")).json()["data"]
    assert (again["inserted"], again["updated"]) == (0, 2)


def test_import_rejects_bad_uploads_and_needs_admin(client):
    good = {"file": ("customers.csv", csv_bytes([RAW_ROW]), "text/csv")}
    assert client.post("/api/customers/import", files=good, headers=H("analyst")).status_code == 403
    txt = {"file": ("customers.txt", b"x", "text/plain")}
    assert client.post("/api/customers/import", files=txt, headers=H("admin")).status_code == 415
    wrong = {"file": ("customers.csv", csv_bytes([{"a": 1, "b": 2}]), "text/csv")}
    r = client.post("/api/customers/import", files=wrong, headers=H("admin"))
    assert r.status_code == 422 and r.json()["error"]["code"] == "missing_columns"


# predictions
def test_prediction_input_errors(client):
    post = lambda body: client.post("/api/predictions/churn", json=body, headers=H("analyst"))
    r = post({"customer": {**FEATURES, "contract_type": "Weekly"}})
    assert r.status_code == 422
    assert any(d["field"] == "customer.contract_type" for d in r.json()["error"]["details"])
    assert post({"customer": {**FEATURES, "internet_service": "No", "online_security": "Yes"}}).status_code == 422
    assert post({"customer": {**FEATURES, "gender": "Male"}}).status_code == 422
    assert post({}).status_code == 422
    assert post({"customer_id": "9999-ZZZZZ"}).status_code == 404
    r = post({"customer_id": "0065-ABCDE"})                                         # a churned customer
    assert r.status_code == 409 and r.json()["error"]["code"] == "customer_not_active"


@pytest.mark.skipif(not MODEL_READY, reason="train first: python -m src.ml.train && python -m src.ml.segment_run")
def test_prediction_success_is_stored_with_version_and_date(client):
    what_if = client.post("/api/predictions/churn", json={"customer": FEATURES}, headers=H("analyst"))
    assert what_if.status_code == 201
    d = what_if.json()["data"]
    assert 0.0 <= d["churn_probability"] <= 1.0 and d["model_version"] and d["prediction_date"]
    assert d["stored_customer"] is False and "not a confirmed decision" in d["notice"]

    stored = client.post("/api/predictions/churn", json={"customer_id": "0000-ABCDE"}, headers=H("analyst"))
    assert stored.status_code == 201 and stored.json()["data"]["customer_id"] == "0000-ABCDE"

    hist = client.get("/api/predictions/history?customer_id=0000-ABCDE&source=api", headers=H("viewer")).json()
    assert hist["meta"]["total"] == 1 and hist["data"][0]["model_version"] == d["model_version"]
    assert client.get("/api/predictions/history?source=api", headers=H("viewer")).json()["meta"]["total"] == 2


def test_prediction_history_filters_and_pagination(client):
    r = client.get("/api/predictions/history?risk_level=High&limit=5", headers=H("viewer")).json()
    assert r["meta"]["total"] == 30 and len(r["data"]) == 5
    assert all(i["risk_level"] == "High" and i["source"] == "batch" for i in r["data"])
    assert client.get("/api/predictions/history?source=nope", headers=H("viewer")).status_code == 422


# analytics
def test_churn_summary(client):
    r = client.get("/api/analytics/churn-summary", headers=H("viewer"))
    assert r.status_code == 200
    k = r.json()["data"]["kpis"]
    assert (k["total_customers"], k["churned_customers"], k["retained_customers"]) == (70, 10, 60)
    assert k["churn_rate_pct"] == 14.3 and k["high_band_customers"] == 30
    assert r.json()["data"]["churn_by_contract"]                                     # grouped table present


# campaigns
CAMPAIGN = {"name": "Test retention calls", "campaign_type": "phone_call", "owner": "lead@example.com",
            "reps": ["rep1", "rep2", "rep3"], "start_date": "2030-01-01", "target_segment": "Critical customers",
            "selection_rule": {"priority_ranks": [1]}, "holdout_share": 0.2,
            "cost_per_contact": 30, "incentive_cost": 20}


def make_campaign(client) -> int:
    r = client.post("/api/campaigns", json=CAMPAIGN, headers=H("analyst"))
    assert r.status_code == 201
    return r.json()["data"]["campaign_id"]


def activity_id(client, cid: int, assignment: str) -> int:
    r = client.get(f"/api/campaigns/{cid}/activities?assignment={assignment}&limit=1", headers=H("analyst"))
    return r.json()["data"][0]["activity_id"]


def test_campaign_preview_and_creation(client):
    p = client.post("/api/campaigns/preview", json={"selection_rule": {"priority_ranks": [1]}, "holdout_share": 0.2},
                    headers=H("analyst")).json()["data"]
    assert (p["matching_customers"], p["treatment"], p["control"]) == (30, 24, 6)

    bad = {**CAMPAIGN, "selection_rule": {"priority_rank": [1]}}                   # typo in the rule key
    assert client.post("/api/campaigns", json=bad, headers=H("analyst")).status_code == 422
    assert client.post("/api/campaigns", json={**CAMPAIGN, "campaign_type": "pigeon"},
                       headers=H("analyst")).status_code == 422
    assert client.post("/api/campaigns", json=CAMPAIGN, headers=H("viewer")).status_code == 403

    r = client.post("/api/campaigns", json=CAMPAIGN, headers=H("analyst")).json()["data"]
    assert (r["enrolled"], r["treatment"], r["control"]) == (30, 24, 6) and r["warnings"]


def test_campaign_conflicts(client):
    make_campaign(client)
    again = client.post("/api/campaigns", json=CAMPAIGN, headers=H("analyst"))
    assert again.status_code == 409                                                 # same name
    other = client.post("/api/campaigns", json={**CAMPAIGN, "name": "Second campaign"}, headers=H("analyst"))
    assert other.status_code == 400                                                 # customers already enrolled
    assert client.get("/api/campaigns/999", headers=H("viewer")).status_code == 404


def test_campaign_workflow_and_holdout_protection(client):
    cid = make_campaign(client)
    treat, control = activity_id(client, cid, "treatment"), activity_id(client, cid, "control")

    log = {"reached": True, "outcome": "accepted_offer"}
    assert client.patch(f"/api/activities/{treat}", json=log, headers=H("analyst")).status_code == 400  # not launched

    assert client.post(f"/api/campaigns/{cid}/launch", headers=H("analyst")).json()["data"]["status"] == "active"
    r = client.patch(f"/api/activities/{treat}", json=log, headers=H("analyst"))
    assert r.status_code == 200 and r.json()["data"]["activity"]["status"] == "contacted"

    r = client.patch(f"/api/activities/{control}", json=log, headers=H("analyst"))   # holdout must not be contacted
    assert r.status_code == 400 and "control" in r.json()["error"]["message"]
    assert client.patch(f"/api/activities/{treat}", json={**log, "assigned_to": "rep2"},
                        headers=H("analyst")).status_code == 422                     # two actions at once
    assert client.patch(f"/api/activities/{treat}", json=log, headers=H("viewer")).status_code == 403
    assert client.patch("/api/activities/999999", json=log, headers=H("analyst")).status_code == 404

    done = client.patch(f"/api/activities/{treat}", json={"retention_outcome": "retained"}, headers=H("analyst"))
    assert done.status_code == 200
    again = client.patch(f"/api/activities/{treat}", json={"retention_outcome": "churned"}, headers=H("analyst"))
    assert again.status_code == 409                                                  # already recorded

    detail = client.get(f"/api/campaigns/{cid}", headers=H("viewer")).json()["data"]
    assert detail["participation"]["reached"] == 1 and detail["costs"]["total_cost"] == 30.0 + 20.0
    assert client.post(f"/api/campaigns/{cid}/complete", headers=H("analyst")).status_code == 403
    assert client.post(f"/api/campaigns/{cid}/complete", headers=H("admin")).status_code == 200


def test_add_activities_validates_customers(client):
    cid = make_campaign(client)
    unknown = client.post(f"/api/campaigns/{cid}/activities", headers=H("analyst"),
                          json={"customer_ids": ["9999-ZZZZZ"], "reps": ["rep1"]})
    assert unknown.status_code == 422 and unknown.json()["error"]["code"] == "customers_not_eligible"
    enrolled = client.post(f"/api/campaigns/{cid}/activities", headers=H("analyst"),
                           json={"customer_ids": ["0000-ABCDE"], "reps": ["rep1"]})
    assert enrolled.status_code == 409                                               # already in this campaign
    free = client.post(f"/api/campaigns/{cid}/activities", headers=H("analyst"),
                       json={"customer_ids": ["0001-ABCDE"], "reps": ["rep1"]})     # a medium-risk customer
    assert free.status_code == 201 and free.json()["data"]["added"] == 1


# reports
def test_retention_report_json_csv_and_campaign(client):
    r = client.get("/api/reports/retention?risk_level=High&limit=5", headers=H("analyst")).json()["data"]
    assert r["summary"]["customers"] == 30 and len(r["items"]) == 5
    assert "not a confirmed decision" in r["summary"]["notice"]

    csv = client.get("/api/reports/retention?format=csv&risk_level=High", headers=H("analyst"))
    assert csv.status_code == 200 and csv.headers["content-type"].startswith("text/csv")
    lines = csv.text.splitlines()
    assert lines[0].startswith("customer_id") and len(lines) == 31

    assert client.get("/api/reports/retention", headers=H("viewer")).status_code == 403
    assert client.get("/api/reports/retention?risk_level=Hihg", headers=H("analyst")).status_code == 422
    assert client.get("/api/reports/retention?campaign_id=999", headers=H("analyst")).status_code == 404

    cid = make_campaign(client)
    camp = client.get(f"/api/reports/retention?campaign_id={cid}", headers=H("analyst")).json()["data"]
    assert camp["comparison"]["computable"] is False and "cannot" in camp["comparison"]["claim"].lower()

    