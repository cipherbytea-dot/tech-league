"""Pustaka aturan 2.3: dokumen sumber, ruleset, dan aturan.

Revision ID: 0002_pustaka_aturan
Revises: 0001_pelacakan
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.db.models import (
    CheckMethod,
    DocumentKind,
    ExtractionStrategy,
    RulesetStatus,
    Severity,
)

revision = "0002_pustaka_aturan"
down_revision = "0001_pelacakan"
branch_labels = None
depends_on = None

DOCUMENT_KIND = sa.Enum(
    DocumentKind,
    name="document_kind",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
RULESET_STATUS = sa.Enum(
    RulesetStatus,
    name="ruleset_status",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
EXTRACTION_STRATEGY = sa.Enum(
    ExtractionStrategy,
    name="extraction_strategy",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
CHECK_METHOD = sa.Enum(
    CheckMethod,
    name="check_method",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
SEVERITY = sa.Enum(
    Severity,
    name="severity",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", DOCUMENT_KIND, nullable=False),
        sa.Column("version_label", sa.String(20), nullable=True),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(120), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("storage_key", sa.String(512), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("parsed_json", JSON_TYPE, nullable=True),
        sa.Column("note", sa.String(1000), nullable=True),
        sa.Column(
            "uploaded_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "project_id",
            "kind",
            "version_label",
            name="uq_documents_project_kind_version",
        ),
    )
    op.create_index("ix_documents_project_kind", "documents", ["project_id", "kind"])
    op.create_index(
        "ix_documents_project_created",
        "documents",
        ["project_id", "created_at"],
    )

    op.create_table(
        "rulesets",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("scheme_code", sa.String(50), nullable=False),
        sa.Column("institution", sa.String(160), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column(
            "source_document_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("documents.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", RULESET_STATUS, nullable=False),
        sa.Column("extraction_strategy", EXTRACTION_STRATEGY, nullable=False),
        sa.Column("warnings", JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "scheme_code",
            "institution",
            "year",
            "version",
            name="uq_rulesets_key_version",
        ),
    )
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

    op.create_table(
        "rules",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "ruleset_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rulesets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("category", sa.String(40), nullable=False),
        sa.Column("requirement", sa.Text(), nullable=False),
        sa.Column("check_method", CHECK_METHOD, nullable=False),
        sa.Column("severity", SEVERITY, nullable=False),
        sa.Column("guide_page", sa.Integer(), nullable=True),
        sa.Column("params", JSON_TYPE, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("ruleset_id", "code", name="uq_rules_ruleset_code"),
    )


def downgrade() -> None:
    op.drop_table("rules")
    op.drop_index("uq_rulesets_active_key", table_name="rulesets")
    op.drop_index("ix_rulesets_key_status", table_name="rulesets")
    op.drop_table("rulesets")
    op.drop_index("ix_documents_project_created", table_name="documents")
    op.drop_index("ix_documents_project_kind", table_name="documents")
    op.drop_table("documents")
