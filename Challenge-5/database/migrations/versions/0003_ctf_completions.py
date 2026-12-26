"""Add ctf_completions table for global CTF completion

Revision ID: 0003_ctf_completions
Revises: 0002_stage2_lead_notes
Create Date: 2026-12-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_ctf_completions"
down_revision: Union[str, None] = "0002_stage2_lead_notes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ctf_completions",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", name="uq_ctf_completions_user_id"),
    )
    op.create_index("ix_ctf_completions_id", "ctf_completions", ["id"])
    op.create_index("ix_ctf_completions_user_id", "ctf_completions", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_ctf_completions_user_id", table_name="ctf_completions")
    op.drop_index("ix_ctf_completions_id", table_name="ctf_completions")
    op.drop_table("ctf_completions")
