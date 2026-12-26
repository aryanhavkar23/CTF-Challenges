"""Add notes column to leads for Stage 2

Revision ID: 0002_stage2_lead_notes
Revises: 0001_initial_schema
Create Date: 2026-12-14
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_stage2_lead_notes"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("notes", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("leads", "notes")
