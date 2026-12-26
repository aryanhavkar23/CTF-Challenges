from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ChallengeStage(Base):
    """CTF challenge stage metadata (5 planned stages; only Stage 1 unlocked in Phase 1)."""

    __tablename__ = "challenge_stages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    stage_number: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    vulnerability_name: Mapped[str] = mapped_column(String(120), nullable=False)
    crm_module: Mapped[str] = mapped_column(String(100), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(40), nullable=False)
    short_description: Mapped[str] = mapped_column(Text, nullable=False)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    is_unlocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    flag: Mapped[Optional["ChallengeFlag"]] = relationship(
        "ChallengeFlag", back_populates="stage", uselist=False
    )
    progress_records: Mapped[list["ChallengeProgress"]] = relationship(
        "ChallengeProgress", back_populates="stage"
    )


class ChallengeFlag(Base):
    """Server-side flag hashes/values isolated from CRM business data."""

    __tablename__ = "challenge_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    stage_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("challenge_stages.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    flag_value: Mapped[str] = mapped_column(String(255), nullable=False)
    explanation_flaw: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_remediation: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    stage: Mapped["ChallengeStage"] = relationship("ChallengeStage", back_populates="flag")


class ChallengeProgress(Base):
    """Tracks per-user completion of CTF stages."""

    __tablename__ = "challenge_progress"
    __table_args__ = (UniqueConstraint("user_id", "stage_id", name="uq_user_stage_progress"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stage_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("challenge_stages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="challenge_progress")
    stage: Mapped["ChallengeStage"] = relationship("ChallengeStage", back_populates="progress_records")


class CTFCompletion(Base):
    """Tracks final global CTF completion per authenticated user."""

    __tablename__ = "ctf_completions"
    __table_args__ = (UniqueConstraint("user_id", name="uq_ctf_completions_user_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
