from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class CustomerOut(BaseModel):
    id: int
    full_name: str
    email: str
    company: str
    phone: str
    status: str
    account_tier: str
    notes: Optional[str] = None
    is_hidden: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class CustomerSearchResponse(BaseModel):
    query: str
    total: int
    hidden_record_discovered: bool
    results: List[CustomerOut]


class DashboardSummary(BaseModel):
    total_customers: int
    active_customers: int
    enterprise_accounts: int
    open_leads: int
    pipeline_value: float
    stages_completed: int
    total_stages: int
    recent_customers: List[CustomerOut]
