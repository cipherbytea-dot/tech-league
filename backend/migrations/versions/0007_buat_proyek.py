"""Buat Proyek 2.8: gaya sitasi proyek dan tenggat resmi ruleset.

Revision ID: 0007_buat_proyek
Revises: 0006_monitoring
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db.models import CitationStyle

revision = "0007_buat_proyek"
down_revision = "0006_monitoring"
branch_labels = None
depends_on = None

CITATION_STYLE = sa.Enum(
    CitationStyle,
    name="citation_style",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch:
        batch.add_column(
            sa.Column(
                "citation_style",
                CITATION_STYLE,
                nullable=False,
                server_default=CitationStyle.AUTO.value,
            )
        )
    with op.batch_alter_table("rulesets") as batch:
        batch.add_column(sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("rulesets") as batch:
        batch.drop_column("deadline_at")
    with op.batch_alter_table("projects") as batch:
        batch.drop_constraint("citation_style", type_="check")
        batch.drop_column("citation_style")
