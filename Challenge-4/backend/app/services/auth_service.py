from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.session import UserSession
from app.models.user import User
from app.services.audit_service import record_audit_log


def authenticate_user(
    db: Session,
    *,
    email: str,
    password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[str, UserSession, User]:
    normalized_email = email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()

    if user is None or not verify_password(password, user.password_hash):
        record_audit_log(
            db,
            user_id=user.id if user else None,
            action="AUTH_LOGIN_FAILED",
            resource_type="session",
            details=f"Failed login attempt for {normalized_email}",
            ip_address=ip_address,
            commit=True,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    token, jti, expires_at = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
    )

    session_row = UserSession(
        user_id=user.id,
        jti=jti,
        ip_address=ip_address,
        user_agent=user_agent[:255] if user_agent else None,
        is_revoked=False,
        expires_at=expires_at,
    )
    db.add(session_row)

    record_audit_log(
        db,
        user_id=user.id,
        action="AUTH_LOGIN_SUCCESS",
        resource_type="session",
        resource_id=jti,
        details="User authenticated via password",
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(session_row)
    return token, session_row, user


def revoke_session(
    db: Session,
    *,
    session_row: UserSession,
    ip_address: str | None = None,
) -> None:
    session_row.is_revoked = True
    record_audit_log(
        db,
        user_id=session_row.user_id,
        action="AUTH_LOGOUT",
        resource_type="session",
        resource_id=session_row.jti,
        details="Session revoked on logout",
        ip_address=ip_address,
    )
    db.commit()


def list_user_sessions(db: Session, *, user_id: int) -> list[UserSession]:
    return (
        db.query(UserSession)
        .filter(UserSession.user_id == user_id)
        .order_by(UserSession.created_at.desc())
        .all()
    )


def revoke_other_sessions(
    db: Session,
    *,
    user_id: int,
    keep_jti: str,
    ip_address: str | None = None,
) -> int:
    sessions = (
        db.query(UserSession)
        .filter(
            UserSession.user_id == user_id,
            UserSession.jti != keep_jti,
            UserSession.is_revoked.is_(False),
        )
        .all()
    )
    for s in sessions:
        s.is_revoked = True
    record_audit_log(
        db,
        user_id=user_id,
        action="AUTH_REVOKE_OTHER_SESSIONS",
        resource_type="session",
        details=f"Revoked {len(sessions)} other session(s)",
        ip_address=ip_address,
    )
    db.commit()
    return len(sessions)


def change_user_password(
    db: Session,
    *,
    user: User,
    current_password: str,
    new_password: str,
    ip_address: str | None = None,
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    user.password_hash = hash_password(new_password)
    record_audit_log(
        db,
        user_id=user.id,
        action="AUTH_PASSWORD_CHANGED",
        resource_type="user",
        resource_id=str(user.id),
        details="Password updated by user",
        ip_address=ip_address,
    )
    db.commit()
