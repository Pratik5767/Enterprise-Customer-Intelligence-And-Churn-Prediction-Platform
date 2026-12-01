from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.analysis.stats import churn_by
from src.api.deps import get_db
from src.api.errors import ApiError, ServiceUnavailable
from src.api.responses import Envelope, ok
from src.api.security import require
from src.api.services import get_horizon
from src.ml import segmentation as seg
from src.ml.segmentation import PREDICTION_NOTICE
from src.reporting import metrics as m
from src.reporting.data import load_history, load_model_meta, load_portfolio



router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

MODEL_INFO_KEYS = [
    "model_version", "model_name", "selection_reason", "trained_at", "dataset_version",
    "dataset_rows", "train_rows", "test_rows", "churn_definition", "excluded_columns",
    "calibration", "threshold", "business_assumptions", "test_metrics_at_threshold",
    "sklearn_version"
]


@router.get("/churn-summary", response_model=Envelope, summary="Churn metrics, risk and revenue at risk")
def churn_summary(include_trend: bool = Query(True), db: Session = Depends(get_db), _: str = Depends(require("viewer"))):
    cfg = seg.load_config()
    risk_order, horizon = seg.ordered_names(cfg["risk_bands"]), get_horizon()
    raw = load_portfolio(db)
    
    if raw.empty:
        raise ApiError(409, "no_data", "No customers are loaded. Import customers first.")
    
    pf, active, scored = m.split_portfolio(raw, horizon)

    data = {"kpis": m.headline_kpis(pf, active, scored, risk_order, horizon),
            "churn_by_contract": churn_by(pf, "contract_type"),
            "churn_by_tenure": churn_by(pf, "tenure_bucket"),
            "notes": m.data_notes(active, scored, risk_order), "notice": PREDICTION_NOTICE}
    
    if not scored.empty:
        data["revenue_by_risk_band"] = m.revenue_by_band(scored, risk_order)
        data["priority_segments"] = m.priority_table(scored)
        data["risk_by_contract"] = m.risk_by_segment(scored, "contract_type", risk_order)
        data["risk_by_tenure"] = m.risk_by_segment(scored, "tenure_bucket", risk_order)
    
    if include_trend:
        data["risk_trend"] = m.risk_trend(load_history(db), cfg["risk_bands"][risk_order[-1]], horizon)
    return ok(data)


@router.get("/model-info", response_model=Envelope, summary="Which model is serving predictions")
def model_info(_: str = Depends(require("viewer"))):
    try:
        meta = load_model_meta()
    except FileNotFoundError as exc:
        raise ServiceUnavailable(f"{exc}") from exc
    
    return ok({**{k: meta.get(k) for k in MODEL_INFO_KEYS}, "notice": PREDICTION_NOTICE})

