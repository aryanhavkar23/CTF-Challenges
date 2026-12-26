from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.core.deps import require_roles
from app.models.user import User

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("")
def get_application_settings(
    current_user: User = Depends(require_roles("ADMIN")),
) -> dict:
    """Return non-sensitive CRM configuration for ADMIN users only."""
    settings = get_settings()
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "active_ctf_stages": [1, 2, 3, 4, 5],
        "planned_ctf_stages": [],
        "stage_1_isolation": "Restricted read-only PostgreSQL role (injectcrm_ctf) + query safety guard",
        "viewer": current_user.email,
    }
