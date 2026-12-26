from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LeadOut(BaseModel):
    id: int
    full_name: str
    email: str
    company: str
    source: str
    stage: str
    estimated_value: float
    notes: Optional[str] = None
    is_hidden: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class LeadSearchRequest(BaseModel):
    """Structured filter request for the Lead Portal NoSQL-like query simulator."""

    filters: Dict[str, Any] = Field(default_factory=dict)


class LeadSearchResponse(BaseModel):
    applied_filter_keys: List[str]
    total: int
    hidden_record_discovered: bool
    results: List[LeadOut]
