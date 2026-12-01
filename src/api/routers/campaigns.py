from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.api.errors import ApiError
from src.api.responses import Envelope, ok, page_meta
from src.api.schemas import ActivityUpdate, AddActivities, CampaignCreate, CampaignPreview
from src.api.security import require
from src.campaigns import service as svc
from src.campaigns.analysis import campaign_costs, load_activities, participation
from src.campaigns.selection import load_eligible, preview, select_customers
from src.db.models import CampaignActivity, RetentionCampaign



router = APIRouter(prefix="/api/campaigns", tags=["Campaigns"])
activities_router = APIRouter(prefix="/api/activities", tags=["Campaigns"])


def campaign_dict(c: RetentionCampaign) -> dict:
    return {
        "campaign_id": c.campaign_id, 
        "campaign_name": c.campaign_name, 
        "campaign_type": c.campaign_type,
        "target_segment": c.target_segment, 
        "selection_rule": c.selection_rule, 
        "owner": c.owner,
        "status": c.status, 
        "start_date": c.start_date, 
        "end_date": c.end_date,
        "outcome_window_days": c.outcome_window_days, 
        "holdout_share": c.holdout_share,
        "cost_per_contact": c.cost_per_contact, 
        "incentive_cost": c.incentive_cost,
        "fixed_cost": c.fixed_cost, 
        "value_horizon_months": c.value_horizon_months,
        "is_synthetic": c.is_synthetic
    }


def activity_dict(a: CampaignActivity) -> dict:
    return {
        "activity_id": a.activity_id, 
        "campaign_id": a.campaign_id, 
        "customer_id": a.customer_id,
        "assignment": a.assignment, 
        "assigned_to": a.assigned_to, 
        "status": a.status,
        "follow_up_date": a.follow_up_date, 
        "contact_attempts": a.contact_attempts,
        "last_contact_at": a.last_contact_at, 
        "outcome": a.outcome,
        "retention_outcome": a.retention_outcome, 
        "retention_outcome_date": a.retention_outcome_date,
        "probability_at_enrollment": a.probability_at_enrollment,
        "risk_level_at_enrollment": a.risk_level_at_enrollment,
        "priority_segment_at_enrollment": a.priority_segment_at_enrollment, 
        "notes": a.notes
    }


def campaign_or_404(db: Session, campaign_id: int) -> RetentionCampaign:
    camp = db.get(RetentionCampaign, campaign_id)
    if camp is None:
        raise HTTPException(404, f"Campaign {campaign_id} not found.")
    return camp


def activity_or_404(db: Session, activity_id: int) -> CampaignActivity:
    act = db.get(CampaignActivity, activity_id)
    if act is None:
        raise HTTPException(404, f"Activity {activity_id} not found.")
    return act


@router.post(
    "/preview", response_model=Envelope, summary="Dry run: who would a rule select, and what could be detected?"
)
def preview_campaign(body: CampaignPreview, db: Session = Depends(get_db), _: str = Depends(require("analyst"))):
    try:
        return ok(preview(db, body.selection_rule, body.holdout_share))
    except ValueError as exc:
        raise ApiError(422, "invalid_selection_rule", str(exc))
    except RuntimeError as exc:
        raise ApiError(409, "no_scores", str(exc))


@router.post("", response_model=Envelope, status_code=201, summary="Create a retention campaign (draft)")
def create_campaign(body: CampaignCreate, db: Session = Depends(get_db), _: str = Depends(require("analyst"))):
    try:
        selected = select_customers(db, body.selection_rule)
    except ValueError as exc:
        raise ApiError(422, "invalid_selection_rule", str(exc))
    except RuntimeError as exc:
        raise ApiError(409, "no_scores", str(exc))
    spec = svc.CampaignSpec(
        name=body.name, 
        campaign_type=body.campaign_type, 
        owner=body.owner, 
        reps=body.reps,
        start_date=body.start_date, 
        target_segment=body.target_segment, 
        selection_rule=body.selection_rule,
        holdout_share=body.holdout_share, 
        cost_per_contact=body.cost_per_contact,
        incentive_cost=body.incentive_cost, 
        fixed_cost=body.fixed_cost,
        outcome_window_days=body.outcome_window_days, 
        max_per_rep=body.max_per_rep, seed=body.seed
    )

    return ok(svc.create_campaign(db, spec, selected))


@router.get("", response_model=Envelope, summary="List campaigns")
def list_campaigns(
    status: Optional[Literal["draft", "active", "completed", "cancelled"]] = None,
    limit: int = Query(50, ge=1, le=200), 
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), 
    _: str = Depends(require("viewer"))
):
    count_stmt, stmt = select(func.count(RetentionCampaign.campaign_id)), select(RetentionCampaign)
    
    if status:
        count_stmt, stmt = (
            count_stmt.where(RetentionCampaign.status == status), stmt.where(RetentionCampaign.status == status)
        )
    
    total = db.scalar(count_stmt)
    items = []
    
    for c in db.scalars(stmt.order_by(RetentionCampaign.campaign_id.desc()).limit(limit).offset(offset)):
        df = load_activities(db, c.campaign_id)
        p, cost = participation(df), campaign_costs(df, c)
        items.append({
            **campaign_dict(c), 
            "enrolled": p["enrolled"], 
            "treatment": p["treatment"],
            "control": p["control"], 
            "reached": p["reached"], 
            "offers_accepted": p["offers_accepted"],
            "total_cost": cost["total_cost"]
        })

    return ok(items, page_meta(total, limit, offset))


@router.get("/{campaign_id}", response_model=Envelope, summary="Campaign details, participation and costs")
def get_campaign(campaign_id: int, db: Session = Depends(get_db), _: str = Depends(require("viewer"))):
    camp = campaign_or_404(db, campaign_id)
    df = load_activities(db, campaign_id)
    return ok({
        "campaign": campaign_dict(camp), 
        "participation": participation(df),
        "costs": campaign_costs(df, camp)
    })


@router.post("/{campaign_id}/launch", response_model=Envelope, summary="Start a draft campaign")
def launch(campaign_id: int, db: Session = Depends(get_db), _: str = Depends(require("analyst"))):
    campaign_or_404(db, campaign_id)
    return ok(svc.launch_campaign(db, campaign_id))


@router.post("/{campaign_id}/complete", response_model=Envelope, summary="Close a campaign (admin)")
def complete(campaign_id: int, end_date: Optional[date] = None, db: Session = Depends(get_db), _: str = Depends(require("admin"))):
    campaign_or_404(db, campaign_id)
    return ok(svc.complete_campaign(db, campaign_id, end_date))


@router.post("/{campaign_id}/cancel", response_model=Envelope, summary="Cancel a campaign (admin)")
def cancel(campaign_id: int, db: Session = Depends(get_db), _: str = Depends(require("admin"))):
    campaign_or_404(db, campaign_id)
    return ok(svc.cancel_campaign(db, campaign_id))


@router.get("/{campaign_id}/activities", response_model=Envelope, summary="List a campaign's activities")
def list_activities(
    campaign_id: int, 
    assigned_to: Optional[str] = None, 
    status: Optional[str] = None, 
    assignment: Optional[Literal["treatment", "control"]] = None, 
    limit: int = Query(50, ge=1, le=500), 
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), 
    _: str = Depends(require("analyst"))
):
    campaign_or_404(db, campaign_id)
    
    A = CampaignActivity
    conds = [A.campaign_id == campaign_id]
    
    for value, column in [(assigned_to, A.assigned_to), (status, A.status), (assignment, A.assignment)]:
        if value:
            conds.append(column == value)
    
    total = db.scalar(select(func.count(A.activity_id)).where(*conds))
    rows = db.scalars(select(A).where(*conds).order_by(A.activity_id).limit(limit).offset(offset)).all()
    return ok([activity_dict(a) for a in rows], page_meta(total, limit, offset))


@router.post(
    "/{campaign_id}/activities", 
    response_model=Envelope, status_code=201, 
    summary="Assign more customers (follow-up activities) to a campaign"
)
def add_activities(
    campaign_id: int, body: AddActivities, db: Session = Depends(get_db), _: str = Depends(require("analyst"))
):
    campaign_or_404(db, campaign_id)
    
    eligible = load_eligible(db)
    found = eligible[eligible["customer_id"].isin(body.customer_ids)]
    missing = sorted(set(body.customer_ids) - set(found["customer_id"]))
    
    if missing:
        raise ApiError(
            422, "customers_not_eligible",
            "Some customers are unknown, not active, or have no stored score.",
            {"customer_ids": missing[:50], "count": len(missing)}
        )
    
    return ok(svc.add_customers(db, campaign_id, found.reset_index(drop=True), body.reps, body.max_per_rep))


@activities_router.get("/queue", response_model=Envelope, summary="A rep's open follow-ups, overdue first")
def rep_queue(
    rep: str = Query(..., min_length=1), db: Session = Depends(get_db), _: str = Depends(require("analyst"))
):
    q = svc.follow_up_queue(db, rep)
    return ok(q, {"total": len(q), "overdue": int(q["overdue"].sum()) if len(q) else 0})


@activities_router.patch(
    "/{activity_id}", 
    response_model=Envelope, 
    summary="Update a follow-up: log a contact, reassign, reschedule, or record the retention result"
)
def update_activity(activity_id: int, body: ActivityUpdate, db: Session = Depends(get_db), _: str = Depends(require("analyst"))):
    act = activity_or_404(db, activity_id)
    if body.reached is not None:
        result = svc.log_outreach(db, activity_id, reached=body.reached, outcome=body.outcome, notes=body.notes, on=body.contact_date)
    elif body.assigned_to is not None:
        result = svc.reassign_activity(db, activity_id, body.assigned_to)
    elif body.follow_up_date is not None:
        result = svc.reschedule_follow_up(db, activity_id, body.follow_up_date)
    else:
        result = svc.record_retention_outcome(
            db, activity_id, retained=body.retention_outcome == "retained", outcome_date=body.outcome_date, overwrite=body.overwrite
        )
    db.refresh(act)
    
    return ok({"change": result, "activity": activity_dict(act)})

