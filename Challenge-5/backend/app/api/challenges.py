import hmac
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user, require_roles
from app.database.session import get_db
from app.models.challenge import ChallengeStage
from app.models.user import User
from app.schemas.challenge import (
    ChallengeListResponse,
    ChallengeStageOut,
    FlagSubmissionRequest,
    FlagSubmissionResponse,
    GlobalFlagSubmitRequest,
    GlobalFlagSubmitResponse,
)
from app.schemas.report import (
    ReportGenerateRequest,
    ReportGenerateResponse,
    ReportOptionsResponse,
    ReportTypeOut,
)
from app.services.clue_service import get_authorized_clue_for_user
from app.services.progression_service import (
    get_user_progress_map,
    has_completed_all_stages,
    is_ctf_completed_for_user,
    is_stage_unlocked_for_user,
    mark_stage_completed,
    record_ctf_completion,
    require_stage_unlocked,
)
from app.services.report_service import (
    REPORT_OPTIONS,
    generate_report_vulnerable,
    verify_stage_4_exploitation,
)

router = APIRouter(prefix="/api/challenges", tags=["Challenges"])


@router.get("", response_model=ChallengeListResponse)
def list_challenges(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChallengeListResponse:
    """Return all 5 challenge stages and the authenticated user's progress."""
    stages = db.query(ChallengeStage).order_by(ChallengeStage.stage_number.asc()).all()
    progress_by_stage_num = get_user_progress_map(db, current_user.id)

    stage_list = []
    completed_count = 0
    for stage in stages:
        prog = progress_by_stage_num.get(stage.stage_number)
        is_completed = bool(prog and prog.is_completed)
        if is_completed:
            completed_count += 1
        stage_list.append(
            ChallengeStageOut(
                id=stage.id,
                stage_number=stage.stage_number,
                title=stage.title,
                vulnerability_name=stage.vulnerability_name,
                crm_module=stage.crm_module,
                difficulty=stage.difficulty,
                short_description=stage.short_description,
                objective=stage.objective,
                is_unlocked=is_stage_unlocked_for_user(db, current_user.id, stage.stage_number),
                is_completed=is_completed,
                attempts=prog.attempts if prog else 0,
                completed_at=prog.completed_at if prog else None,
                clue=get_authorized_clue_for_user(
                    db,
                    current_user.id,
                    stage.stage_number,
                    progress_map=progress_by_stage_num,
                ),
            )
        )

    all_stages_done = has_completed_all_stages(db, current_user.id)
    ctf_done = is_ctf_completed_for_user(db, current_user.id)

    return ChallengeListResponse(
        stages=stage_list,
        completed_count=completed_count,
        total_count=len(stage_list),
        all_stages_completed=all_stages_done,
        ctf_completed=ctf_done,
    )


@router.post("/global-flag", response_model=GlobalFlagSubmitResponse)
def submit_global_flag(
    payload: GlobalFlagSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GlobalFlagSubmitResponse:
    """
    Verify the single global CTF flag for the authenticated user after all
    five stages have been completed in ChallengeProgress.
    """
    if not has_completed_all_stages(db, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="All five challenge stages must be completed before submitting the global flag.",
        )

    submitted = payload.flag.strip().encode("utf-8")
    expected = get_settings().GLOBAL_FLAG.encode("utf-8")
    if not hmac.compare_digest(submitted, expected):
        return GlobalFlagSubmitResponse(
            correct=False,
            ctf_completed=is_ctf_completed_for_user(db, current_user.id),
            message="Incorrect global flag.",
        )

    record_ctf_completion(db, current_user.id)
    return GlobalFlagSubmitResponse(
        correct=True,
        ctf_completed=True,
        message="Congratulations! Global CTF completed.",
    )


@router.post("/submit", response_model=FlagSubmissionResponse)
def submit_flag(
    payload: FlagSubmissionRequest,
    current_user: User = Depends(get_current_user),
) -> FlagSubmissionResponse:
    """Legacy flag-based stage completion is disabled; stages complete via vulnerability verification."""
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Legacy flag-based stage completion is disabled. Solve each stage directly in the CRM.",
    )


@router.get("/stage4/options", response_model=ReportOptionsResponse)
def get_participant_stage4_options(
    current_user: User = Depends(require_roles("CTF_PARTICIPANT")),
    _stage_user: User = Depends(require_stage_unlocked(4)),
) -> ReportOptionsResponse:
    """Dedicated Stage 4 options endpoint for CTF_PARTICIPANT (Approach A)."""
    return ReportOptionsResponse(
        report_types=[ReportTypeOut(**opt) for opt in REPORT_OPTIONS],
        default_quarter="Q4",
    )


@router.post("/stage4/simulate", response_model=ReportGenerateResponse)
def simulate_participant_stage4_report(
    payload: ReportGenerateRequest,
    current_user: User = Depends(require_roles("CTF_PARTICIPANT")),
    _stage_user: User = Depends(require_stage_unlocked(4)),
    db: Session = Depends(get_db),
) -> ReportGenerateResponse:
    """Dedicated Stage 4 simulated command-injection endpoint for CTF_PARTICIPANT (Approach A)."""
    executed_ops, output, audit_exposed = generate_report_vulnerable(
        payload.report_type, payload.quarter
    )
    if verify_stage_4_exploitation(
        payload.report_type, payload.quarter, executed_ops, audit_exposed
    ):
        mark_stage_completed(db, current_user.id, 4)
    return ReportGenerateResponse(
        report_type=payload.report_type,
        quarter=payload.quarter,
        executed_operations=executed_ops,
        output=output,
        audit_exposed=audit_exposed,
    )
