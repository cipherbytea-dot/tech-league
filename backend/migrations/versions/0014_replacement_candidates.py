"""Usulan pengganti untuk referensi bermasalah (Tugas 2 Fase 3).

Revision ID: 0014_replacement_candidates
Revises: 0013_fix_approval_actor_role
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0014_replacement_candidates"
down_revision = "0013_fix_approval_actor_role"
branch_labels = None
depends_on = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    with op.batch_alter_table("references") as batch:
        batch.add_column(sa.Column("replacement", JSON_TYPE, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("references") as batch:
        batch.drop_column("replacement")
