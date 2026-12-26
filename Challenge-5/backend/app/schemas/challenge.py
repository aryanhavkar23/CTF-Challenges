from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class StageClueOut(BaseModel):
    clue_number: int
    next_stage_number: int
    destination_module: str
    clue_text: str


class ChallengeStageOut(BaseModel):
    id: int
    stage_number: int
    title: str
    vulnerability_name: str
    crm_module: str
    difficulty: str
    short_description: str
    objective: str
    is_unlocked: bool
    is_completed: bool = False
    attempts: int = 0
    completed_at: Optional[datetime] = None
    clue: Optional[StageClueOut] = None


class ChallengeListResponse(BaseModel):
    stages: List[ChallengeStageOut]
    completed_count: int
    total_count: int
    all_stages_completed: bool = False
    ctf_completed: bool = False


class GlobalFlagSubmitRequest(BaseModel):
    flag: str


class GlobalFlagSubmitResponse(BaseModel):
    correct: bool
    ctf_completed: bool
    message: str


class FlagSubmissionRequest(BaseModel):
    stage_number: int
    flag: str


class FlagSubmissionResponse(BaseModel):
    correct: bool
    stage_number: int
    message: str
    is_completed: bool
    explanation_flaw: Optional[str] = None
    explanation_remediation: Optional[str] = None
