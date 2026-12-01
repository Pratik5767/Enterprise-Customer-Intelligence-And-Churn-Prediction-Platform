from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.api.errors import ApiError
from src.api.responses import ok
from src.api.schemas import Contract
from src.api.security import require
from src.api.services import get_horizon
from src.campaigns.analysis import analyse
from src.db.models import RetentionCampaign
from src.ml import segmentation as seg
from src.ml.segmentation import PREDICTION_NOTICE
from src.reporting import metrics as m
from src.reporting.data import load_portfolio
from src.reporting.exports import ReportFilter, apply_filters, export_frame, sanitize_for_csv
from src.api.routers.campaigns import campaign_dict



router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/retention", summary="Retention report: customer risk list (JSON/CSV) or one campaign's results")
def retention_report(
    campaign_id: Optional[int] = Query(None, description="Return this campaign's analysis instead"),
    fmt: Literal["json", "csv"] = Query("json", alias="format"),
    status: Optional[list[Literal["active", "churned"]]] = Query(None),
    risk_level: Optional[list[str]] = Query(None), value_tier: Optional[list[str]] = Query(None),
    priority_rank: Optional[list[int]] = Query(None), contract_type: Optional[list[Contract]] = Query(None),
    min_probability: Optional[float] = Query(None, ge=0, le=1),
    max_probability: Optional[float] = Query(None, ge=0, le=1),
    min_tenure: Optional[int] = Query(None, ge=0), max_tenure: Optional[int] = Query(None, ge=0),
    flagged_only: bool = False, limit: int = Query(1000, ge=1, le=50000),
    db: Session = Depends(get_db), _: str = Depends(require("analyst"))
):
    if campaign_id is not None:
        camp = db.get(RetentionCampaign, campaign_id)
        if camp is None:
            raise HTTPException(404, f"Campaign {campaign_id} not found.")
        if fmt == "csv":
            raise ApiError(400, "format_not_supported", "Campaign reports are available as JSON only.")
        a = analyse(db, campaign_id)
        return ok({"campaign": campaign_dict(camp), "participation": a["participation"], "costs": a["costs"],
                   "retention_by_group": a["retention"], "comparison": a["comparison"],
                   "economics": a["economics"], "randomisation_check": a["balance"],
                   "reached_vs_not_reached_descriptive_only": a["reached_vs_not"]})

    cfg = seg.load_config()
    flt = ReportFilter(statuses=status, risk_levels=risk_level, value_tiers=value_tier,
                       priority_ranks=priority_rank, contract_types=contract_type,
                       min_probability=min_probability, max_probability=max_probability,
                       min_tenure=min_tenure, max_tenure=max_tenure, flagged_only=flagged_only)
    
    try:
        flt.validate(seg.ordered_names(cfg["risk_bands"]), seg.ordered_names(cfg["value_tiers"]))
    except ValueError as exc:
        raise ApiError(422, "invalid_filter", str(exc))

    pf, _, _ = m.split_portfolio(load_portfolio(db), get_horizon())
    d = apply_filters(pf, flt)
    out = export_frame(d.head(limit))

    if fmt == "csv":
        return Response(
            content=sanitize_for_csv(out).to_csv(index=False), media_type="text/csv",
            headers={
                "Content-Disposition": 'attachment; filename="retention_report.csv"',
                "X-Row-Count": str(len(out))
            }
        )
    
    summary = {
        "customers": len(d), 
        "returned": len(out), 
        "flagged_for_review": int(d["flagged_for_review"].sum()),
        "avg_probability": float(d["probability"].mean()),
        "expected_annual_revenue_at_risk": round(float(d["expected_revenue_at_risk"].sum()), 2),
        "by_risk_level": d["risk_level"].value_counts().to_dict(), "notice": PREDICTION_NOTICE
    }
    
    return ok({"summary": summary, "items": out})

