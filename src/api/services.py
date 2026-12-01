from datetime import datetime, timezone

import pandas as pd
from sqlalchemy.orm import Session

from src.api.errors import ServiceUnavailable
from src.db.predictions import store_predictions
from src.ml import segmentation as seg
from src.ml.predict import load_model
from src.ml.scoring import score_customers
from src.ml.segmentation import PREDICTION_NOTICE
from src.ml.settings import HORIZON_MONTHS, INPUT_FEATURES
from src.reporting.data import load_model_meta



def get_scoring_context():
    """
    Model, segmentation config and value cut-offs. 503 with a clear message if training was not run.
    """
    
    try:
        _, meta = load_model()
        cfg = seg.load_config()
        cutoffs = seg.load_cutoffs(meta["model_version"])
    except FileNotFoundError as exc:
        raise ServiceUnavailable(
            f"The model is not ready. {exc} "
            "Train with `python -m src.ml.train`, then run `python -m src.ml.segment_run`."
        ) from exc
    
    return cfg, cutoffs, meta


def get_horizon() -> int:
    try:
        return load_model_meta()["business_assumptions"]["horizon_months"]
    except FileNotFoundError:
        return HORIZON_MONTHS


def score_record(db: Session, record: dict, customer_id: str | None = None) -> dict:
    """
    Score one record through the SAME pipeline as batch scoring, store it, and return the result.
    """
    
    cfg, cutoffs, _ = get_scoring_context()
    raw = pd.DataFrame([{c: record[c] for c in INPUT_FEATURES}])
    scored = score_customers(raw, cfg, cutoffs)
    scored.insert(0, "customer_id", [customer_id])           # None for what-if records
    batch_id = "api-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    ids = store_predictions(db, scored, batch_id, source="api")
    db.commit()

    r = scored.iloc[0]
    return {
        "prediction_id": ids[0], 
        "customer_id": customer_id, 
        "stored_customer": customer_id is not None,
        "churn_probability": float(r["churn_probability"]), 
        "risk_level": str(r["risk_level"]),
        "flagged_for_review": bool(r["flagged_for_review"]), 
        "threshold": float(r["threshold"]),
        "value_tier": str(r["value_tier"]), 
        "priority_segment": str(r["priority_segment"]),
        "priority_rank": int(r["priority_rank"]),
        "expected_annual_revenue_at_risk": float(r["expected_revenue_at_risk"]),
        "review_action": r["review_action"], 
        "plain_language": r["plain_language_risk"],
        "risk_factors": r["top_risk_factors"], 
        "protective_factors": r["top_protective_factors"],
        "model_version": r["model_version"], 
        "prediction_date": r["prediction_date"],
        "notice": PREDICTION_NOTICE,
    }

