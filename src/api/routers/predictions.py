from datetime import date, datetime, time, timedelta, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.api.errors import ApiError
from src.api.responses import Envelope, ok, page_meta
from src.api.schemas import PredictionRequest
from src.api.security import require
from src.api.services import score_record
from src.db.models import ChurnPrediction, Customer
from src.ml.settings import INPUT_FEATURES
from src.reporting.settings import SYNTHETIC_PREFIX



router = APIRouter(prefix="/api/predictions", tags=["Predictions"])


@router.post(
    "/churn", response_model=Envelope, status_code=201, summary="Generate a churn prediction (stored customer or what-if record)"
)
def predict_churn(req: PredictionRequest, db: Session = Depends(get_db), _: str = Depends(require("analyst"))):
    if req.customer_id is not None:
        cust = db.get(Customer, req.customer_id)
        if cust is None:
            raise HTTPException(404, f"Customer {req.customer_id} not found.")
        
        if cust.subscription_status != "active":
            raise ApiError(
                409, "customer_not_active",
                f"Customer {req.customer_id} is recorded as churned; only active customers are scored."
            )
        return ok(score_record(db, {c: getattr(cust, c) for c in INPUT_FEATURES}, cust.customer_id))
    return ok(score_record(db, req.customer.model_dump(), None))


@router.get("/history", response_model=Envelope, summary="Retrieve stored prediction history")
def prediction_history(
    customer_id: Optional[str] = None, 
    batch_id: Optional[str] = None,
    source: Optional[Literal["batch", "api"]] = None, 
    model_version: Optional[str] = None,
    risk_level: Optional[str] = None, 
    from_date: Optional[date] = None, 
    to_date: Optional[date] = None,
    include_synthetic: bool = Query(False, description="Include FAKE demo history (synthetic-... batches)"),
    limit: int = Query(50, ge=1, le=500), 
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), _: str = Depends(require("viewer"))
):
    P = ChurnPrediction
    
    conds = []
    if customer_id:
        conds.append(P.customer_id == customer_id)
    if batch_id:
        conds.append(P.batch_id == batch_id)
    if source:
        conds.append(P.source == source)
    if model_version:
        conds.append(P.model_version == model_version)
    if risk_level:
        conds.append(P.risk_level == risk_level)
    if from_date:
        conds.append(P.prediction_date >= datetime.combine(from_date, time.min, tzinfo=timezone.utc))
    if to_date:
        conds.append(P.prediction_date < datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=timezone.utc))
    if not include_synthetic:
        conds.append(~P.batch_id.like(SYNTHETIC_PREFIX + "%"))

    count_stmt, stmt = select(func.count(P.prediction_id)), select(P)
    
    if conds:
        count_stmt, stmt = count_stmt.where(*conds), stmt.where(*conds)
    
    total = db.scalar(count_stmt)
    
    rows = db.scalars(
        stmt.order_by(P.prediction_date.desc(), P.prediction_id.desc()).limit(limit).offset(offset)
    ).all()

    items = [{
        "prediction_id": r.prediction_id, "customer_id": r.customer_id, "batch_id": r.batch_id,
        "source": r.source, "model_version": r.model_version, "probability": r.probability,
        "threshold": r.threshold, "flagged_for_review": r.flagged_for_review,
        "risk_level": r.risk_level, "value_tier": r.value_tier, "priority_segment": r.priority_segment,
        "risk_factors": r.top_risk_factors, "protective_factors": r.top_protective_factors,
        "prediction_date": r.prediction_date,
        "is_synthetic": r.batch_id.startswith(SYNTHETIC_PREFIX)
    } for r in rows]

    return ok(items, page_meta(total, limit, offset))

