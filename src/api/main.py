import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.api.errors import ApiError, register_error_handlers
from src.api.responses import Envelope, ok
from src.api.routers import analytics, campaigns, customers, predictions, reports
from src.api.security import load_keys
from src.db.session import Base, engine
from src.ml.predict import load_model



log = logging.getLogger("churn_api")

DESCRIPTION = """
    Enterprise Customer Intelligence & Churn Prediction Platform.

    **Authentication:** send your key in the `X-API-Key` header (use the Authorize button).
    Roles: `viewer` < `analyst` < `admin`.

    **Responsible use:** a risk score is a likelihood, not a confirmed decision by the customer to leave.
    Scores support human review and must not trigger automatic account actions.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_keys()                                   # fail fast if API_KEYS is malformed
    Base.metadata.create_all(bind=engine)
    
    try:
        load_model()
    except FileNotFoundError:
        log.warning("No trained model found yet. Prediction endpoints will answer 503 until you run "
                    "`python -m src.ml.train` and `python -m src.ml.segment_run`.")
    yield


app = FastAPI(title="Churn Intelligence API", version="1.0.0", description=DESCRIPTION, lifespan=lifespan)

register_error_handlers(app)

for r in (customers.router, predictions.router, analytics.router, campaigns.router, campaigns.activities_router, reports.router):
    app.include_router(r)


@app.get("/health", response_model=Envelope, tags=["System"], summary="Is the service up? (no key needed)")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise ApiError(503, "database_unavailable", "The database cannot be reached.")
    
    try:
        _, meta = load_model()
        model = {"ready": True, "version": meta["model_version"], "trained_at": meta["trained_at"]}
    except FileNotFoundError:
        model = {"ready": False}
    
    return ok({"api": "ok", "database": "ok", "model": model})

