"""Tenggat proyek opsional.

Revision ID: 0015_proyek_tanpa_tenggat
Revises: 0014_replacement_candidates
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0015_proyek_tanpa_tenggat"
down_revision = "0014_replacement_candidates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch:
        batch.alter_column(
            "deadline_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=True,
        )


def downgrade() -> None:
    with op.batch_alter_table("projects") as batch:
        batch.alter_column(
            "deadline_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
        )
