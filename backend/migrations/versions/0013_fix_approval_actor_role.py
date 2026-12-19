"""Perbaiki actor_role di approvals: izinkan 'peneliti'.

Revision ID: 0013_fix_approval_actor_role
Revises: 0012_tautan_baca_saja
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0013_fix_approval_actor_role"
down_revision = "0012_tautan_baca_saja"
branch_labels = None
depends_on = None

OLD_ROLE = sa.Enum(
    "pengusul",
    "peninjau",
    name="role",
    native_enum=False,
    create_constraint=True,
)
NEW_ROLE = sa.Enum(
    "peneliti",
    name="role",
    native_enum=False,
    create_constraint=True,
)


def upgrade() -> None:
    with op.batch_alter_table("approvals") as batch:
        batch.alter_column(
            "actor_role",
            existing_type=OLD_ROLE,
            type_=NEW_ROLE,
            existing_nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("approvals") as batch:
        batch.alter_column(
            "actor_role",
            existing_type=NEW_ROLE,
            type_=OLD_ROLE,
            existing_nullable=False,
        )
