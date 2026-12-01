import re
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.campaigns.constants import CAMPAIGN_TYPES, OUTCOMES
from src.campaigns.selection import RULE_KEYS
from src.config import ADDON_COLS, CUSTOMER_ID_PATTERN, MAX_TENURE



YesNo =         Literal["Yes", "No"]
AddOn =         Literal["Yes", "No", "No internet service"]
MultipleLines = Literal["Yes", "No", "No phone service"]
Internet =      Literal["DSL", "Fiber optic", "No"]
Contract =      Literal["Month-to-month", "One year", "Two year"]
Payment =       Literal["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]


EXAMPLE_CUSTOMER = {
    "tenure": 5, 
    "monthly_charges": 70.0, 
    "total_charges": 350.0, 
    "senior_citizen": "No", 
    "partner": "No",
    "dependents": "No", 
    "phone_service": "Yes", 
    "multiple_lines": "No", 
    "internet_service": "Fiber optic",
    "online_security": "No", 
    "online_backup": "No", 
    "device_protection": "No", 
    "tech_support": "No",
    "streaming_tv": "Yes", 
    "streaming_movies": "No", 
    "contract_type": "Month-to-month",
    "paperless_billing": "Yes", 
    "payment_method": "Electronic check"
}


class CustomerFeatures(BaseModel):
    """The exact inputs the model uses. Gender is deliberately not accepted."""
    
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [EXAMPLE_CUSTOMER]})

    tenure: int =               Field(ge=0, le=MAX_TENURE, description="Months as a customer")
    monthly_charges: float =    Field(gt=0, le=1000)
    total_charges: float =      Field(ge=0)
    senior_citizen: YesNo
    partner: YesNo
    dependents: YesNo
    phone_service: YesNo
    multiple_lines: MultipleLines
    internet_service: Internet
    online_security: AddOn
    online_backup: AddOn
    device_protection: AddOn
    tech_support: AddOn
    streaming_tv: AddOn
    streaming_movies: AddOn
    contract_type: Contract
    paperless_billing: YesNo
    payment_method: Payment

    @model_validator(mode="after")
    def check_services_are_consistent(self):
        """Same service rules as Module 1, so API input can't contradict stored data."""
        
        if self.internet_service == "No":
            bad = [c for c in ADDON_COLS if getattr(self, c) != "No internet service"]
            if bad:
                raise ValueError(f"internet_service is 'No', so {bad} must be 'No internet service'")
        else:
            bad = [c for c in ADDON_COLS if getattr(self, c) == "No internet service"]
            if bad:
                raise ValueError(f"the customer has internet, so {bad} cannot be 'No internet service'")
        
        if self.phone_service == "No" and self.multiple_lines != "No phone service":
            raise ValueError("phone_service is 'No', so multiple_lines must be 'No phone service'")
        
        if self.phone_service == "Yes" and self.multiple_lines == "No phone service":
            raise ValueError("the customer has phone service, so multiple_lines cannot be 'No phone service'")
        
        return self


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    customer_id:    Optional[str] = Field(None, pattern=CUSTOMER_ID_PATTERN, description="Score a stored, active customer")
    customer:       Optional[CustomerFeatures] = Field(None, description="Score a what-if record instead")

    @model_validator(mode="after")
    def exactly_one(self):
        if (self.customer_id is None) == (self.customer is None):
            raise ValueError("Provide either 'customer_id' (a stored customer) or 'customer' (a what-if record), not both and not neither.")
        return self


class CampaignPreview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    selection_rule: dict
    holdout_share: float = Field(0.2, ge=0, le=0.5)

    @field_validator("selection_rule")
    @classmethod
    def known_keys(cls, v):
        unknown = sorted(set(v) - RULE_KEYS)
        if unknown:
            raise ValueError(f"unknown selection-rule keys {unknown}. Allowed: {sorted(RULE_KEYS)}")
        return v


class CampaignCreate(CampaignPreview):
    name: str =                 Field(min_length=3, max_length=120)
    campaign_type: str
    owner: str =                Field(min_length=3, max_length=80)
    reps: list[str] =           Field(min_length=1, max_length=50)
    start_date: date
    target_segment: str =       Field(min_length=3, max_length=200)
    cost_per_contact: float =   Field(30.0, ge=0)
    incentive_cost: float =     Field(0.0, ge=0)
    fixed_cost: float =         Field(0.0, ge=0)
    outcome_window_days: int =  Field(90, ge=1, le=365)
    max_per_rep: Optional[int] = Field(None, ge=1)
    seed: int = 42

    @field_validator("campaign_type")
    @classmethod
    def known_type(cls, v):
        if v not in CAMPAIGN_TYPES:
            raise ValueError(f"must be one of {CAMPAIGN_TYPES}")
        return v

    @field_validator("reps")
    @classmethod
    def distinct_reps(cls, v):
        v = [r.strip() for r in v]
        if any(not r for r in v) or len(set(v)) != len(v):
            raise ValueError("reps must be distinct, non-empty names")
        return v


class AddActivities(BaseModel):
    model_config = ConfigDict(extra="forbid")
    customer_ids: list[str] =       Field(min_length=1, max_length=2000)
    reps: list[str] =               Field(min_length=1, max_length=50)
    max_per_rep: Optional[int] =    Field(None, ge=1)

    @field_validator("customer_ids")
    @classmethod
    def valid_ids(cls, v):
        bad = [i for i in v if not re.fullmatch(CUSTOMER_ID_PATTERN, i)]
        if bad:
            raise ValueError(f"malformed customer ids: {bad[:5]}")
        return list(dict.fromkeys(v))


class ActivityUpdate(BaseModel):
    """Exactly ONE action per request, so a request either fully succeeds or changes nothing."""
    
    model_config = ConfigDict(extra="forbid")
    reached: Optional[bool] =       Field(None, description="Log a contact attempt: was the customer reached?")
    outcome: Optional[str] =        Field(None, description=f"Needed when reached=true: one of {OUTCOMES}")
    notes: Optional[str] =          Field(None, max_length=500)
    contact_date: Optional[date] =  None
    assigned_to: Optional[str] =    Field(None, min_length=1, max_length=80)
    follow_up_date: Optional[date] = None
    retention_outcome: Optional[Literal["retained", "churned"]] = None
    outcome_date: Optional[date] =   None
    overwrite: bool =               False

    @model_validator(mode="after")
    def one_action(self):
        actions = [
            self.reached is not None, self.assigned_to is not None, self.follow_up_date is not None, self.retention_outcome is not None
        ]

        if sum(actions) != 1:
            raise ValueError("Send exactly one action per request: log a contact ('reached'), reassign "
                             "('assigned_to'), reschedule ('follow_up_date') or record the final result "
                             "('retention_outcome').")
        if self.reached is True and self.outcome not in OUTCOMES:
            raise ValueError(f"reached=true needs an 'outcome' from {OUTCOMES}")
        if self.reached is not True and self.outcome is not None:
            raise ValueError("'outcome' is only used together with reached=true")
        return self

    