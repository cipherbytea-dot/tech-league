"""Peran peneliti: hapus peninjau, Gerbang 2, dan status gerbang lama.

Revision ID: 0011_peran_peneliti
Revises: 0010_password_reset
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0011_peran_peneliti"
down_revision = "0010_password_reset"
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
OLD_PROJECT_STATUS = sa.Enum(
    "draft",
    "checking",
    "needs_revision",
    "awaiting_review",
    "submitted",
    "archived",
    name="project_status",
    native_enum=False,
    create_constraint=True,
)
NEW_PROJECT_STATUS = sa.Enum(
    "draft",
    "checking",
    "needs_revision",
    "submitted",
    "archived",
    name="project_status",
    native_enum=False,
    create_constraint=True,
)
OLD_RUN_STATUS = sa.Enum(
    "queued",
    "running",
    "awaiting_gate1",
    "awaiting_gate2",
    "completed",
    "rejected",
    "failed",
    "cancelled",
    name="run_status",
    native_enum=False,
    create_constraint=True,
)
NEW_RUN_STATUS = sa.Enum(
    "queued",
    "running",
    "awaiting_approval",
    "completed",
    "rejected",
    "failed",
    "cancelled",
    name="run_status",
    native_enum=False,
    create_constraint=True,
)
OLD_APPROVAL_DECISION = sa.Enum(
    "accept",
    "reject",
    "edit",
    "authorize",
    name="approval_decision",
    native_enum=False,
    create_constraint=True,
)
NEW_APPROVAL_DECISION = sa.Enum(
    "accept",
    "reject",
    "edit",
    name="approval_decision",
    native_enum=False,
    create_constraint=True,
)
NEW_ACTIVE_FILTER = "status IN ('queued','running','awaiting_approval')"
OLD_ACTIVE_FILTER = "status IN ('queued','running','awaiting_gate1','awaiting_gate2')"


def upgrade() -> None:
    # Normalisasi data lama sebelum constraint baru dipasang.
    op.execute("UPDATE users SET role = 'peneliti' WHERE role IN ('pengusul', 'peninjau')")
    op.execute(
        "UPDATE runs SET status = 'awaiting_approval' "
        "WHERE status IN ('awaiting_gate1', 'awaiting_gate2')"
    )
    op.execute("UPDATE projects SET status = 'checking' WHERE status = 'awaiting_review'")
    op.execute("DELETE FROM approvals WHERE gate = 2 OR decision = 'authorize'")

    with op.batch_alter_table("users") as batch:
        batch.alter_column(
            "role",
            existing_type=OLD_ROLE,
            type_=NEW_ROLE,
            existing_nullable=False,
        )

    op.drop_index("uq_runs_active_project", table_name="runs")
    with op.batch_alter_table("runs") as batch:
        batch.alter_column(
            "status",
            existing_type=OLD_RUN_STATUS,
            type_=NEW_RUN_STATUS,
            existing_nullable=False,
        )
    op.create_index(
        "uq_runs_active_project",
        "runs",
        ["project_id"],
        unique=True,
        postgresql_where=sa.text(NEW_ACTIVE_FILTER),
        sqlite_where=sa.text(NEW_ACTIVE_FILTER),
    )

    op.drop_index("ix_projects_reviewer_id", table_name="projects")
    with op.batch_alter_table("projects") as batch:
        batch.drop_column("reviewer_id")
        batch.alter_column(
            "status",
            existing_type=OLD_PROJECT_STATUS,
            type_=NEW_PROJECT_STATUS,
            existing_nullable=False,
        )

    op.drop_index("uq_approvals_gate2", table_name="approvals")
    with op.batch_alter_table("approvals") as batch:
        batch.alter_column(
            "decision",
            existing_type=OLD_APPROVAL_DECISION,
            type_=NEW_APPROVAL_DECISION,
            existing_nullable=False,
        )


def downgrade() -> None:
    op.execute("UPDATE users SET role = 'pengusul' WHERE role = 'peneliti'")
    op.execute("UPDATE runs SET status = 'awaiting_gate1' WHERE status = 'awaiting_approval'")

    with op.batch_alter_table("approvals") as batch:
        batch.alter_column(
            "decision",
            existing_type=NEW_APPROVAL_DECISION,
            type_=OLD_APPROVAL_DECISION,
            existing_nullable=False,
        )
    op.create_index(
        "uq_approvals_gate2",
        "approvals",
        ["run_id", "gate"],
        unique=True,
        postgresql_where=sa.text("gate = 2"),
        sqlite_where=sa.text("gate = 2"),
    )

    with op.batch_alter_table("projects") as batch:
        batch.alter_column(
            "status",
            existing_type=NEW_PROJECT_STATUS,
            type_=OLD_PROJECT_STATUS,
            existing_nullable=False,
        )
        batch.add_column(
            sa.Column(
                "reviewer_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("users.id"),
                nullable=True,
            )
        )
    op.create_index("ix_projects_reviewer_id", "projects", ["reviewer_id"])

    op.drop_index("uq_runs_active_project", table_name="runs")
    with op.batch_alter_table("runs") as batch:
        batch.alter_column(
            "status",
            existing_type=NEW_RUN_STATUS,
            type_=OLD_RUN_STATUS,
            existing_nullable=False,
        )
    op.create_index(
        "uq_runs_active_project",
        "runs",
        ["project_id"],
        unique=True,
        postgresql_where=sa.text(OLD_ACTIVE_FILTER),
        sqlite_where=sa.text(OLD_ACTIVE_FILTER),
    )

    with op.batch_alter_table("users") as batch:
        batch.alter_column(
            "role",
            existing_type=NEW_ROLE,
            type_=OLD_ROLE,
            existing_nullable=False,
        )
