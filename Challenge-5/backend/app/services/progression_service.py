from datetime import datetime, timezone
from typing import Dict

from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.challenge import ChallengeProgress, ChallengeStage, CTFCompletion
from app.models.user import User


def get_user_progress_map(db: Session, user_id: int) -> Dict[int, ChallengeProgress]:
    """Return a mapping of stage_number -> ChallengeProgress for a given user."""
    rows = (
        db.query(ChallengeProgress, ChallengeStage.stage_number)
        .join(ChallengeStage, ChallengeProgress.stage_id == ChallengeStage.id)
        .filter(ChallengeProgress.user_id == user_id)
        .all()
    )
    return {stage_num: prog for prog, stage_num in rows}


def is_stage_unlocked_for_user(db: Session, user_id: int, stage_number: int) -> bool:
    """
    Compute per-user sequential stage unlock state from ChallengeProgress.
    Ignores global ChallengeStage.is_unlocked.
    - Stage 1 is always unlocked.
    - Stage N (2..5) is unlocked only when Stage N-1 is completed for `user_id`.
    """
    if stage_number <= 1:
        return True
    progress_map = get_user_progress_map(db, user_id)
    prev = progress_map.get(stage_number - 1)
    return bool(prev and prev.is_completed)


def require_stage_unlocked(stage_number: int):
    """FastAPI dependency enforcing per-user sequential stage unlocking."""

    def _checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if not is_stage_unlocked_for_user(db, current_user.id, stage_number):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Stage {stage_number} is locked. Complete Stage {stage_number - 1} first.",
            )
        return current_user

    return _checker


def mark_stage_completed(db: Session, user_id: int, stage_number: int) -> None:
    """Record or update verified completion of `stage_number` for `user_id`."""
    stage = (
        db.query(ChallengeStage)
        .filter(ChallengeStage.stage_number == stage_number)
        .first()
    )
    if not stage:
        return

    progress = (
        db.query(ChallengeProgress)
        .filter(
            ChallengeProgress.user_id == user_id,
            ChallengeProgress.stage_id == stage.id,
        )
        .first()
    )
    if not progress:
        progress = ChallengeProgress(
            user_id=user_id,
            stage_id=stage.id,
            is_completed=True,
            attempts=1,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(progress)
    else:
        progress.attempts += 1
        progress.is_completed = True
        if progress.completed_at is None:
            progress.completed_at = datetime.now(timezone.utc)
    db.commit()


def has_completed_all_stages(db: Session, user_id: int) -> bool:
    """Return True iff all five CTF stages (1..5) are completed by `user_id`."""
    progress_map = get_user_progress_map(db, user_id)
    return all(
        bool(progress_map.get(stage_num) and progress_map[stage_num].is_completed)
        for stage_num in range(1, 6)
    )


def is_ctf_completed_for_user(db: Session, user_id: int) -> bool:
    """Return True if `user_id` has a persisted global CTF completion record."""
    return (
        db.query(CTFCompletion.id)
        .filter(CTFCompletion.user_id == user_id)
        .first()
        is not None
    )


def record_ctf_completion(db: Session, user_id: int) -> None:
    """Idempotently record global CTF completion for `user_id` without duplicates."""
    if is_ctf_completed_for_user(db, user_id):
        return
    try:
        db.add(CTFCompletion(user_id=user_id))
        db.commit()
    except IntegrityError:
        db.rollback()
