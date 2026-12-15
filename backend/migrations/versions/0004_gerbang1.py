"""Gerbang 1 4.2: tabel temuan, persetujuan, audit, dan kunci idempotensi.

Revision ID: 0004_gerbang1
Revises: 0003_referensi
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.db.models import (
    ApprovalDecision,
    ApprovalTarget,
    Confidence,
    FindingStatus,
    Role,
    Severity,
)

revision = "0004_gerbang1"
down_revision = "0003_referensi"
branch_labels = None
depends_on = None

SEVERITY = sa.Enum(
    Severity,
    name="severity",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
CONFIDENCE = sa.Enum(
    Confidence,
    name="confidence",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
FINDING_STATUS = sa.Enum(
    FindingStatus,
    name="finding_status",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
ROLE = sa.Enum(
    Role,
    name="role",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
APPROVAL_TARGET = sa.Enum(
    ApprovalTarget,
    name="approval_target",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
APPROVAL_DECISION = sa.Enum(
    ApprovalDecision,
    name="approval_decision",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "findings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("rule_id", sa.Uuid(as_uuid=True), sa.ForeignKey("rules.id"), nullable=True),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", SEVERITY, nullable=False),
        sa.Column("confidence", CONFIDENCE, nullable=False),
        sa.Column("evidence", JSON_TYPE, nullable=False),
        sa.Column("status", FINDING_STATUS, nullable=False),
        sa.Column("proposal", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_findings_run_severity_status", "findings", ["run_id", "severity", "status"])
    op.create_index("ix_findings_run_code", "findings", ["run_id", "code"])

    op.create_table(
        "approvals",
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
            nullable=False,
        ),
        sa.Column("gate", sa.SmallInteger(), nullable=False),
        sa.Column(
            "actor_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("actor_role", ROLE, nullable=False),
        sa.Column("target_type", APPROVAL_TARGET, nullable=False),
        sa.Column("target_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("decision", APPROVAL_DECISION, nullable=False),
        sa.Column("note", sa.String(1000), nullable=True),
        sa.Column("edited_payload", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_approvals_run_gate", "approvals", ["run_id", "gate"])
    op.create_index(
        "uq_approvals_gate_target",
        "approvals",
        ["run_id", "gate", "target_type", "target_id"],
        unique=True,
        postgresql_where=sa.text("target_id IS NOT NULL"),
        sqlite_where=sa.text("target_id IS NOT NULL"),
    )
    op.create_index(
        "uq_approvals_gate2",
        "approvals",
        ["run_id", "gate"],
        unique=True,
        postgresql_where=sa.text("gate = 2"),
        sqlite_where=sa.text("gate = 2"),
    )

    op.create_table(
        "audit_log",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("runs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "actor_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("target_type", sa.String(30), nullable=True),
        sa.Column("target_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("metadata", JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_log_project_created", "audit_log", ["project_id", "created_at"])

    op.create_table(
        "idempotency_keys",
        sa.Column("key", sa.String(128), primary_key=True),
        sa.Column("scope", sa.String(40), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("response_status", sa.Integer(), nullable=False),
        sa.Column("response_body", JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("idempotency_keys")
    op.drop_index("ix_audit_log_project_created", table_name="audit_log")
    op.drop_table("audit_log")
    op.drop_index("uq_approvals_gate2", table_name="approvals")
    op.drop_index("uq_approvals_gate_target", table_name="approvals")
    op.drop_index("ix_approvals_run_gate", table_name="approvals")
    op.drop_table("approvals")
    op.drop_index("ix_findings_run_code", table_name="findings")
    op.drop_index("ix_findings_run_severity_status", table_name="findings")
    op.drop_table("findings")
