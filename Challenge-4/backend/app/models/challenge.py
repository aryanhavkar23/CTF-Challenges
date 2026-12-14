from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class ChallengeProgress(Base):
    __tablename__ = "challenge_progress"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    stage_1_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    stage_2_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    stage_3_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    stage_4_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    stage_5_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    discovered_ghost_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User", back_populates="challenge_progress")


class ChallengeFlag(Base):
    __tablename__ = "challenge_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    flag_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    flag_value: Mapped[str] = mapped_column(String(255), nullable=False)
    ghost_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
