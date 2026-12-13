"""Revisi awal tabel pelacakan 2.6."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.db.models import (
    ProjectStatus,
    Role,
    RunEventType,
    RunStatus,
)

revision = "0001_pelacakan"
down_revision = None
branch_labels = None
depends_on = None

ROLE = sa.Enum(
    Role,
    name="role",
    native_enum=False,
    values_callable=lambda items: [item.value for item in items],
)
PROJECT_STATUS = sa.Enum(
    ProjectStatus,
    name="project_status",
    native_enum=False,
    values_callable=lambda items: [item.value for item in items],
)
RUN_STATUS = sa.Enum(
    RunStatus,
    name="run_status",
    native_enum=False,
    values_callable=lambda items: [item.value for item in items],
)
RUN_EVENT_TYPE = sa.Enum(
    RunEventType,
    name="run_event_type",
    native_enum=False,
    values_callable=lambda items: [item.value for item in items],
)
JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
ACTIVE_FILTER = "status IN ('queued','running','awaiting_gate1','awaiting_gate2')"


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("role", ROLE, nullable=False),
        sa.Column("institution", sa.String(160), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "owner_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "reviewer_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("scheme_code", sa.String(50), nullable=False),
        sa.Column("scheme_name", sa.String(200), nullable=False),
        sa.Column("institution", sa.String(160), nullable=False),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", PROJECT_STATUS, nullable=False),
        sa.Column("goal", sa.Text(), nullable=True),
        sa.Column("data_consent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retention_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_projects_owner_id", "projects", ["owner_id"])
    op.create_index("ix_projects_reviewer_id", "projects", ["reviewer_id"])
    op.create_index("ix_projects_status", "projects", ["status"])

    op.create_table(
        "runs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("ruleset_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("status", RUN_STATUS, nullable=False),
        sa.Column("plan", JSON_TYPE, nullable=True),
        sa.Column("penggugur_open", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("catatan_open", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("readiness_score", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(40), nullable=True),
        sa.Column("error_message", sa.String(300), nullable=True),
        sa.Column(
            "created_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_runs_project_created", "runs", ["project_id", "created_at"])
    op.create_index("ix_runs_status", "runs", ["status"])
    op.create_index(
        "uq_runs_active_project",
        "runs",
        ["project_id"],
        unique=True,
        postgresql_where=sa.text(ACTIVE_FILTER),
        sqlite_where=sa.text(ACTIVE_FILTER),
    )

    op.create_table(
        "run_events",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "run_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("type", RUN_EVENT_TYPE, nullable=False),
        sa.Column("tool_name", sa.String(40), nullable=True),
        sa.Column("message", sa.String(300), nullable=True),
        sa.Column("payload", JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("run_id", "seq", name="uq_run_events_run_seq"),
    )
    op.create_index("ix_run_events_run_seq", "run_events", ["run_id", "seq"])


def downgrade() -> None:
    op.drop_index("ix_run_events_run_seq", table_name="run_events")
    op.drop_table("run_events")
    op.drop_index("uq_runs_active_project", table_name="runs")
    op.drop_index("ix_runs_status", table_name="runs")
    op.drop_index("ix_runs_project_created", table_name="runs")
    op.drop_table("runs")
    op.drop_index("ix_projects_status", table_name="projects")
    op.drop_index("ix_projects_reviewer_id", table_name="projects")
    op.drop_index("ix_projects_owner_id", table_name="projects")
    op.drop_table("projects")
    op.drop_table("users")
