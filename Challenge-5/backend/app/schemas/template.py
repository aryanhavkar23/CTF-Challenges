from typing import Dict, List
from pydantic import BaseModel, Field


class TemplatePresetOut(BaseModel):
    id: str
    name: str
    subject: str
    body: str


class TemplatePresetsResponse(BaseModel):
    recipient_context: Dict[str, str]
    presets: List[TemplatePresetOut]


class TemplatePreviewRequest(BaseModel):
    subject: str = Field(..., min_length=1)
    body: str = Field(..., min_length=1)


class TemplatePreviewResponse(BaseModel):
    rendered_subject: str
    rendered_body: str
    recipient_context: Dict[str, str]
    hidden_value_exposed: bool
