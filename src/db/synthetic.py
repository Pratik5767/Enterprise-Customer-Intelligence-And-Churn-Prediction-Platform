"""
Generate SYNTHETIC usage, billing and support rows. Independent of churn BY DESIGN.
"""

import argparse
from datetime import timedelta

import numpy as np
import pandas as pd
from sqlalchemy import delete, insert, select

from src.config import SNAPSHOT_DATE
from src.db.models import BillingRecord, Customer, CustomerUsage, SupportInteraction
from src.db.session import Base, SessionLocal, engine



TYPES = ["billing_query", "technical_issue", "plan_change", "complaint", "general_enquiry"]
BASE_WEIGHTS = np.array([0.30, 0.30, 0.12, 0.08, 0.20])


def _periods(n: int) -> list:
    """First day of each of the last n months, newest first, counting back from the snapshot date."""
    base = pd.Period(SNAPSHOT_DATE, freq="M")
    return [(base - k).start_time.date() for k in range(n)]


def _bulk(db, model, rows: list, chunk: int = 10_000) -> None:
    for i in range(0, len(rows), chunk):
        db.execute(insert(model), rows[i:i + chunk])


def generate(db, seed: int = 42, billing_months: int = 12, usage_months: int = 6) -> dict:
    rng = np.random.default_rng(seed)
    
    customers = db.execute(
        select(
            Customer.customer_id, Customer.tenure, Customer.monthly_charges, 
            Customer.payment_method,Customer.internet_service, Customer.phone_service, 
            Customer.streaming_tv, Customer.streaming_movies, Customer.tech_support
        )
    ).all()
    
    if not customers:
        raise SystemExit("No customers in the database. Run: python -m src.ingestion.pipeline")

    snapshot = pd.Timestamp(SNAPSHOT_DATE).date()
    bill_periods, use_periods = _periods(billing_months), _periods(usage_months)
    billing, usage, support = [], [], []

    for c in customers:
        # Billing: one row per month for up to the last 12 months of tenure
        late_p, fail_p = (0.07, 0.02) if c.payment_method == "Electronic check" else (0.04, 0.01)
        
        for period in bill_periods[:min(c.tenure, billing_months)]:
            u = rng.random()
            status = "failed" if u < fail_p else "late" if u < fail_p + late_p else "paid"
            billing.append({
                "customer_id": c.customer_id, 
                "billing_period": period,
                "amount": round(float(c.monthly_charges), 2), 
                "payment_status": status,
                "is_synthetic": True
            })

        # Usage: only metrics for services the customer actually holds
        for period in use_periods[:min(c.tenure, usage_months)]:
            m = {}
            if c.internet_service != "No":
                base_gb = 60.0 if c.internet_service == "Fiber optic" else 25.0
                m["data_gb"] = round(float(rng.gamma(4.0, base_gb / 4.0)), 1)
            if c.phone_service == "Yes":
                m["call_minutes"] = int(rng.gamma(3.0, 100.0))
            streams = (c.streaming_tv == "Yes") + (c.streaming_movies == "Yes")
            if streams:
                m["streaming_hours"] = round(float(rng.gamma(3.0, 8.0 * streams / 3.0)), 1)
            usage.append({
                "customer_id": c.customer_id, 
                "usage_period": period,
                "usage_metrics": m, 
                "is_synthetic": True
            })

        # Support: more months as a customer means more chances to call; tech support holders call less
        if c.tenure > 0:
            lam = min(c.tenure * 0.03 * (0.6 if c.tech_support == "Yes" else 1.0), 8.0)
            weights = BASE_WEIGHTS.copy()
            if c.internet_service == "No":
                weights[1] = 0.0                     # no internet, no technical issues
            
            weights = weights / weights.sum()
            start = snapshot - timedelta(days=int(c.tenure) * 30)
            for _ in range(int(rng.poisson(lam))):
                day = start + timedelta(days=int(rng.integers(0, int(c.tenure) * 30)))
                support.append({
                    "customer_id": c.customer_id, 
                    "interaction_type": str(rng.choice(TYPES, p=weights)),
                    "interaction_date": day, "is_synthetic": True
                })

    for model in (CustomerUsage, BillingRecord, SupportInteraction):     # idempotent: replace old synthetic rows
        db.execute(delete(model).where(model.is_synthetic.is_(True)))
    
    _bulk(db, BillingRecord, billing)
    _bulk(db, CustomerUsage, usage)
    _bulk(db, SupportInteraction, support)
    db.commit()
    
    return {
        "billing_records": len(billing), 
        "usage_rows": len(usage), 
        "support_interactions": len(support)
    }




if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    Base.metadata.create_all(bind=engine)
    
    with SessionLocal() as session:
        print("Generated SYNTHETIC rows:", generate(session, seed=a.seed))

