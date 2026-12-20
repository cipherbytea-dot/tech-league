"""Tautan baca-saja tanpa login (Tahap 2).

Revision ID: 0012_tautan_baca_saja
Revises: 0011_peran_peneliti
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0012_tautan_baca_saja"
down_revision = "0011_peran_peneliti"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "share_links",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("token_hash", name="uq_share_links_token_hash"),
    )
    op.create_index("ix_share_links_project", "share_links", ["project_id"])


def downgrade() -> None:
    op.drop_index("ix_share_links_project", table_name="share_links")
    op.drop_table("share_links")
