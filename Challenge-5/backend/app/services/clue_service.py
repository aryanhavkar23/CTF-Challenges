from typing import Dict, Optional

from sqlalchemy.orm import Session

from app.models.challenge import ChallengeProgress
from app.schemas.challenge import StageClueOut
from app.services.progression_service import get_user_progress_map

# Backend-only registry of approved storyline clues (Stages 1-4).
# Clues are never stored in CRM tables or frontend assets.
_STAGE_CLUES: Dict[int, dict] = {
    1: {
        "clue_number": 1,
        "next_stage_number": 2,
        "destination_module": "Lead Portal",
        "clue_text": (
            "BlackVault Holdings executive Evelyn Vance and the Lead Portal's "
            "structured filters point toward the next challenge."
        ),
    },
    2: {
        "clue_number": 2,
        "next_stage_number": 3,
        "destination_module": "Email Template Preview",
        "clue_text": (
            "Julian Mercer / Obsidian Ventures points toward the Q4 Enterprise "
            "Renewal email template."
        ),
    },
    3: {
        "clue_number": 3,
        "next_stage_number": 4,
        "destination_module": "Report Generator",
        "clue_text": (
            "The internal template context connects Northstar Logistics and Q4 "
            "Enterprise Renewal to Quarterly Revenue Summary (Q4). Investigate "
            "the quarter parameter in the Stage 4 Report Generator challenge."
        ),
    },
    4: {
        "clue_number": 4,
        "next_stage_number": 5,
        "destination_module": "Employee Directory",
        "clue_text": (
            "The restricted audit operation points toward the restricted Security "
            "department profile in Employee Directory."
        ),
    },
}


def get_authorized_clue_for_user(
    db: Session,
    user_id: int,
    stage_number: int,
    progress_map: Optional[Dict[int, ChallengeProgress]] = None,
) -> Optional[StageClueOut]:
    """
    Return the clue unlocked by completing `stage_number` for `user_id`, or None
    if the stage is not completed by that user or has no associated clue.
    """
    clue_data = _STAGE_CLUES.get(stage_number)
    if not clue_data:
        return None

    user_progress = progress_map if progress_map is not None else get_user_progress_map(db, user_id)
    prog = user_progress.get(stage_number)
    if not (prog and prog.is_completed):
        return None

    return StageClueOut(**clue_data)
