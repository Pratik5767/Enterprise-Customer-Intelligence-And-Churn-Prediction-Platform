import io
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Path as PathParam, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from src.api.deps import get_db
from src.api.errors import ApiError
from src.api.responses import Envelope, ok, page_meta
from src.api.schemas import Contract, Internet, Payment
from src.api.security import require
from src.config import CUSTOMER_ID_PATTERN
from src.db.load import upsert_customers
from src.db.models import BillingRecord, ChurnPrediction, Customer, SupportInteraction
from src.ingestion.loader import load_csv
from src.ingestion.pipeline import process
from src.ml import segmentation as seg
from src.ml.segmentation import PREDICTION_NOTICE
from src.reporting.customer_report import customer_report



router = APIRouter(prefix="/api/customers", tags=["Customers"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_IMPORT_ROWS = 20_000

P = aliased(ChurnPrediction)

SORTS = {
    "customer_id": Customer.customer_id, "tenure": Customer.tenure,
    "monthly_charges": Customer.monthly_charges, "probability": P.probability
}


def _latest_batch():
    """
    Each customer's most recent BATCH prediction id (what-if/API predictions never replace it).
    """
    
    return (select(ChurnPrediction.customer_id, func.max(ChurnPrediction.prediction_id).label("last_id"))
            .where(ChurnPrediction.customer_id.is_not(None), ChurnPrediction.source == "batch")
            .group_by(ChurnPrediction.customer_id).subquery())


def _row(c: Customer, p) -> dict:
    return {
        "customer_id": c.customer_id, "subscription_status": c.subscription_status, "tenure": c.tenure,
        "contract_type": c.contract_type, "internet_service": c.internet_service,
        "payment_method": c.payment_method, "monthly_charges": c.monthly_charges,
        "total_charges": c.total_charges, "subscription_start": c.subscription_start,
        "latest_prediction": None if p is None else {
            "probability": p.probability, "risk_level": p.risk_level, "value_tier": p.value_tier,
            "priority_segment": p.priority_segment, "flagged_for_review": p.flagged_for_review,
            "model_version": p.model_version, "prediction_date": p.prediction_date
        }
    }


@router.post("/import", response_model=Envelope, summary="Import customer records from a CSV file")
def import_customers(
    file: UploadFile = File(..., description="CSV in the Telco column format"),
    dry_run: bool = Query(False, description="Validate only; store nothing"),
    db: Session = Depends(get_db), _: str = Depends(require("admin"))
):
    if not (file.filename or "").lower().endswith(".csv"):
        raise ApiError(415, "unsupported_file", "Upload a .csv file.")
    
    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    
    if len(content) > MAX_UPLOAD_BYTES:
        raise ApiError(413, "file_too_large", f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    
    try:
        raw = load_csv(io.BytesIO(content))
    except Exception:
        raise ApiError(400, "unreadable_csv", "The file could not be read as CSV (check encoding and delimiter).")
    
    if raw.empty:
        raise ApiError(422, "empty_file", "The file contains no rows.")
    
    if len(raw) > MAX_IMPORT_ROWS:
        raise ApiError(413, "too_many_rows", f"At most {MAX_IMPORT_ROWS:,} rows can be imported at once.")
    
    try:
        valid, rejected, summary = process(raw)
    except ValueError as exc:                                 # raised when expected columns are missing
        raise ApiError(422, "missing_columns", str(exc))

    ids = valid["customer_id"].tolist() if len(valid) else []
    existing = set()
    
    for i in range(0, len(ids), 500):
        existing.update(db.scalars(select(Customer.customer_id).where(Customer.customer_id.in_(ids[i:i + 500]))))
    
    updated = sum(1 for i in ids if i in existing)

    if ids and not dry_run:
        db_df = valid.copy()
        db_df["subscription_start"] = db_df["subscription_start"].dt.date
        upsert_customers(db_df, db=db)
        db.commit()

    return ok({
        "dry_run": dry_run, 
        "received": summary["total_rows"], 
        "valid": len(valid), 
        "rejected": len(rejected),
        "inserted": len(ids) - updated, 
        "updated": updated,
        "rejection_reasons": summary["rejection_reasons"],
        "total_charges_repaired": summary["total_charges_repaired_for_new_customers"],
        "outliers_flagged": summary["outliers_flagged"],
        "rejected_preview": rejected.head(20)
    })


@router.get("", response_model=Envelope, summary="List customers with filters")
def list_customers(
        status: Optional[Literal["active", "churned"]] = None,
        contract_type: Optional[Contract] = None, 
        internet_service: Optional[Internet] = None,
        payment_method: Optional[Payment] = None, 
        risk_level: Optional[list[str]] = Query(None),
        min_tenure: Optional[int] = Query(None, ge=0), 
        max_tenure: Optional[int] = Query(None, ge=0),
        min_monthly_charges: Optional[float] = Query(None, ge=0),
        max_monthly_charges: Optional[float] = Query(None, ge=0),
        min_probability: Optional[float] = Query(None, ge=0, le=1),
        max_probability: Optional[float] = Query(None, ge=0, le=1),
        sort_by: Literal["customer_id", "tenure", "monthly_charges", "probability"] = "customer_id",
        descending: bool = False, limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0),
        db: Session = Depends(get_db), _: str = Depends(require("viewer"))
    ):
    allowed = seg.ordered_names(seg.load_config()["risk_bands"])
    bad = sorted(set(risk_level or []) - set(allowed))
    if bad:
        raise ApiError(422, "invalid_filter", f"Unknown risk level {bad}. Allowed: {allowed}")

    conds = []
    if status:
        conds.append(Customer.subscription_status == status)
    if contract_type:
        conds.append(Customer.contract_type == contract_type)
    if internet_service:
        conds.append(Customer.internet_service == internet_service)
    if payment_method:
        conds.append(Customer.payment_method == payment_method)
    if risk_level:
        conds.append(P.risk_level.in_(risk_level))
    
    for value, column, op in [
        (min_tenure, Customer.tenure, "ge"), (max_tenure, Customer.tenure, "le"),
        (min_monthly_charges, Customer.monthly_charges, "ge"),
        (max_monthly_charges, Customer.monthly_charges, "le"),
        (min_probability, P.probability, "ge"), (max_probability, P.probability, "le")
    ]:
        if value is not None:
            conds.append(column >= value if op == "ge" else column <= value)

    latest = _latest_batch()

    def joined(stmt):
        stmt = (stmt.outerjoin(latest, latest.c.customer_id == Customer.customer_id)
                    .outerjoin(P, P.prediction_id == latest.c.last_id))
        return stmt.where(*conds) if conds else stmt

    total = db.scalar(joined(select(func.count(Customer.customer_id)).select_from(Customer)))
    order = SORTS[sort_by].desc() if descending else SORTS[sort_by].asc()
    rows = db.execute(
        joined(select(Customer, P)).order_by(order, Customer.customer_id).limit(limit).offset(offset)
    ).all()

    return ok([_row(c, p) for c, p in rows], page_meta(total, limit, offset))


@router.get("/{customer_id}", response_model=Envelope, summary="Customer profile, risk and history")
def get_customer(
    customer_id: str = PathParam(..., pattern=CUSTOMER_ID_PATTERN),
    db: Session = Depends(get_db), _: str = Depends(require("viewer"))
):
    rep = customer_report(db, customer_id)
    
    if rep is None:
        raise HTTPException(404, f"Customer {customer_id} not found.")
    
    rep["history"] = rep["history"].tail(50)
    billed = db.scalar(select(func.count(BillingRecord.billing_id)).where(BillingRecord.customer_id == customer_id))
    not_paid = db.scalar(
        select(func.count(BillingRecord.billing_id)).where(
            BillingRecord.customer_id == customer_id, BillingRecord.payment_status != "paid"
        )
    )
    support = dict(db.execute(select(SupportInteraction.interaction_type, func.count())
                              .where(SupportInteraction.customer_id == customer_id)
                              .group_by(SupportInteraction.interaction_type)).all())
    
    rep["billing_summary"] = {"records": billed, "late_or_failed": not_paid,
                              "note": "Synthetic data: generated independently of churn."}
    rep["support_summary"] = {"interactions_by_type": support,
                              "note": "Synthetic data: generated independently of churn."}
    rep["notice"] = PREDICTION_NOTICE
    return ok(rep)