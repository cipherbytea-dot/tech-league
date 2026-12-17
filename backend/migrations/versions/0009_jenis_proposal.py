"""Jenis proposal 2.1: kolom ``proposal_type`` pada proyek dan ruleset.

Revision ID: 0009_jenis_proposal
Revises: 0008_eksekusi_revisi
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db.models import ProposalType

revision = "0009_jenis_proposal"
down_revision = "0008_eksekusi_revisi"
branch_labels = None
depends_on = None

PROPOSAL_TYPE = sa.Enum(
    ProposalType,
    name="proposal_type",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
DEFAULT_TYPE = ProposalType.PENELITIAN.value


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch:
        batch.add_column(
            sa.Column(
                "proposal_type",
                PROPOSAL_TYPE,
                nullable=False,
                server_default=DEFAULT_TYPE,
            )
        )

    # Kunci ruleset ikut memuat jenis proposal: satu skema bisa dipakai
    # beberapa jenis, dan tiap jenis punya pustaka aturannya sendiri.
    with op.batch_alter_table("rulesets") as batch:
        batch.add_column(
            sa.Column(
                "proposal_type",
                PROPOSAL_TYPE,
                nullable=False,
                server_default=DEFAULT_TYPE,
            )
        )
        batch.drop_constraint("uq_rulesets_key_version", type_="unique")
        batch.create_unique_constraint(
            "uq_rulesets_key_version",
            ["scheme_code", "institution", "proposal_type", "year", "version"],
        )

    op.drop_index("ix_rulesets_key_status", table_name="rulesets")
    op.create_index(
        "ix_rulesets_key_status",
        "rulesets",
        ["scheme_code", "institution", "proposal_type", "year", "status"],
    )
    op.drop_index("uq_rulesets_active_key", table_name="rulesets")
    op.create_index(
        "uq_rulesets_active_key",
        "rulesets",
        ["scheme_code", "institution", "proposal_type", "year"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
        sqlite_where=sa.text("status = 'active'"),
    )


def downgrade() -> None:
    op.drop_index("uq_rulesets_active_key", table_name="rulesets")
    op.drop_index("ix_rulesets_key_status", table_name="rulesets")
    with op.batch_alter_table("rulesets") as batch:
        batch.drop_constraint("uq_rulesets_key_version", type_="unique")
        batch.create_unique_constraint(
            "uq_rulesets_key_version",
            ["scheme_code", "institution", "year", "version"],
        )
        batch.drop_constraint("proposal_type", type_="check")
        batch.drop_column("proposal_type")
    op.create_index(
        "ix_rulesets_key_status",
        "rulesets",
        ["scheme_code", "institution", "year", "status"],
    )
    op.create_index(
        "uq_rulesets_active_key",
        "rulesets",
        ["scheme_code", "institution", "year"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
        sqlite_where=sa.text("status = 'active'"),
    )
    with op.batch_alter_table("projects") as batch:
        batch.drop_constraint("proposal_type", type_="check")
        batch.drop_column("proposal_type")
