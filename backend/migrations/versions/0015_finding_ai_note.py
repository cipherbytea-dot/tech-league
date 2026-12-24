"""Penjelasan model untuk temuan catatan (Bagian B).

Revision ID: 0015_finding_ai_note
Revises: 0014_replacement_candidates
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0015_finding_ai_note"
down_revision = "0014_replacement_candidates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("findings") as batch:
        batch.add_column(sa.Column("ai_note", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("findings") as batch:
        batch.drop_column("ai_note")
