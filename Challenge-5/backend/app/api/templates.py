from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.template import (
    TemplatePresetOut,
    TemplatePresetsResponse,
    TemplatePreviewRequest,
    TemplatePreviewResponse,
)
from app.services.progression_service import mark_stage_completed, require_stage_unlocked
from app.services.template_service import (
    PUBLIC_RECIPIENT_CONTEXT,
    TEMPLATE_PRESETS,
    render_template_secure,
    render_template_vulnerable,
)

router = APIRouter(prefix="/api/templates", tags=["Email Templates"])

CRM_ROLES = ("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE")


@router.get("/presets", response_model=TemplatePresetsResponse)
def get_template_presets(
    current_user: User = Depends(
        require_roles("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE", "CTF_PARTICIPANT")
    ),
) -> TemplatePresetsResponse:
    """Return fictional email template presets and public recipient context."""
    return TemplatePresetsResponse(
        recipient_context=PUBLIC_RECIPIENT_CONTEXT,
        presets=[TemplatePresetOut(**p) for p in TEMPLATE_PRESETS],
    )


@router.post("/preview", response_model=TemplatePreviewResponse)
def preview_email_template(
    payload: TemplatePreviewRequest,
    current_user: User = Depends(
        require_roles("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE", "CTF_PARTICIPANT")
    ),
    _stage_user: User = Depends(require_stage_unlocked(3)),
    db: Session = Depends(get_db),
) -> TemplatePreviewResponse:
    """
    Render an email template preview using the Stage 3 simulated template engine.
    """
    rendered_subject, rendered_body, hidden_exposed = render_template_vulnerable(
        payload.subject, payload.body
    )
    if hidden_exposed:
        # Differential check: confirm secure public-only renderer rejects the template
        try:
            render_template_secure(payload.subject, payload.body)
        except HTTPException:
            mark_stage_completed(db, current_user.id, 3)
    return TemplatePreviewResponse(
        rendered_subject=rendered_subject,
        rendered_body=rendered_body,
        recipient_context=PUBLIC_RECIPIENT_CONTEXT,
        hidden_value_exposed=hidden_exposed,
    )
