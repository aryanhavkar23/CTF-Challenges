from typing import List
from pydantic import BaseModel, Field


class ReportTypeOut(BaseModel):
    id: str
    name: str
    description: str


class ReportOptionsResponse(BaseModel):
    report_types: List[ReportTypeOut]
    default_quarter: str


class ReportGenerateRequest(BaseModel):
    report_type: str = Field(..., min_length=1, max_length=32)
    quarter: str = Field(default="Q4", min_length=1, max_length=80)


class ReportGenerateResponse(BaseModel):
    report_type: str
    quarter: str
    executed_operations: List[str]
    output: str
    audit_exposed: bool
