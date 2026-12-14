from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.deps import get_current_session, get_current_user
from app.database.session import get_db
from app.models.session import UserSession
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutResponse,
    PasswordChangeRequest,
    SessionOut,
    TokenResponse,
    UserOut,
)
from app.services.auth_service import (
    authenticate_user,
    change_user_password,
    list_user_sessions,
    revoke_other_sessions,
    revoke_session,
)

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    token, session_row, user = authenticate_user(
        db,
        email=payload.email,
        password=payload.password,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return TokenResponse(
        access_token=token,
        expires_at=session_row.expires_at,
        user=UserOut.model_validate(user),
    )


@router.post("/logout", response_model=LogoutResponse)
def logout(
    request: Request,
    current_session: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    ip_address = request.client.host if request.client else None
    jti = current_session.jti
    revoke_session(db, session_row=current_session, ip_address=ip_address)
    return LogoutResponse(detail="Session terminated", revoked_jti=jti)


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.get("/sessions", response_model=list[SessionOut])
def read_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SessionOut]:
    rows = list_user_sessions(db, user_id=current_user.id)
    return [SessionOut.model_validate(row) for row in rows]


@router.post("/sessions/revoke-others")
def revoke_others(
    request: Request,
    current_session: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> dict[str, int | str]:
    ip_address = request.client.host if request.client else None
    count = revoke_other_sessions(
        db,
        user_id=current_session.user_id,
        keep_jti=current_session.jti,
        ip_address=ip_address,
    )
    return {"detail": "Other sessions revoked", "revoked_count": count}


@router.post("/change-password")
def update_password(
    payload: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    ip_address = request.client.host if request.client else None
    change_user_password(
        db,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
        ip_address=ip_address,
    )
    return {"detail": "Password updated successfully"}
