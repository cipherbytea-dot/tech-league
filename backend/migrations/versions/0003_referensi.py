"""Verifikasi referensi 3.1: tabel referensi dan percobaan verifikasi.

Revision ID: 0003_referensi
Revises: 0002_pustaka_aturan
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.db.models import ReferenceStatus, VerifiedVia

revision = "0003_referensi"
down_revision = "0002_pustaka_aturan"
branch_labels = None
depends_on = None

REFERENCE_STATUS = sa.Enum(
    ReferenceStatus,
    name="reference_status",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
VERIFIED_VIA = sa.Enum(
    VerifiedVia,
    name="verified_via",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "references",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("runs.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("raw_hash", sa.String(64), nullable=False),
        sa.Column("doi", sa.String(255), nullable=True),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("authors", sa.Text(), nullable=True),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("journal", sa.String(300), nullable=True),
        sa.Column("status", REFERENCE_STATUS, nullable=False),
        sa.Column("verified_via", VERIFIED_VIA, nullable=True),
        sa.Column("metadata_match", JSON_TYPE, nullable=True),
        sa.Column("retraction_note", sa.Text(), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("project_id", "raw_hash", name="uq_references_project_raw_hash"),
    )
    op.create_index("ix_references_project_status", "references", ["project_id", "status"])
    op.create_index("ix_references_doi", "references", ["doi"])
    op.create_index(
        "uq_references_project_doi",
        "references",
        ["project_id", "doi"],
        unique=True,
        postgresql_where=sa.text("doi IS NOT NULL"),
        sqlite_where=sa.text("doi IS NOT NULL"),
    )

    op.create_table(
        "verification_attempts",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "reference_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("references.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source", VERIFIED_VIA, nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("found", sa.Boolean(), nullable=False),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("response_excerpt", JSON_TYPE, nullable=True),
        sa.Column("error_code", sa.String(40), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_verification_attempts_reference",
        "verification_attempts",
        ["reference_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_verification_attempts_reference", table_name="verification_attempts")
    op.drop_table("verification_attempts")
    op.drop_index("uq_references_project_doi", table_name="references")
    op.drop_index("ix_references_doi", table_name="references")
    op.drop_index("ix_references_project_status", table_name="references")
    op.drop_table("references")
