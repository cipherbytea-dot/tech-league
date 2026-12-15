"""Pemantauan pascapengajuan 4.5: jadwal dan peringatan.

Revision ID: 0006_monitoring
Revises: 0005_gerbang2
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db.models import MonitoringAlertKind, ReferenceStatus

revision = "0006_monitoring"
down_revision = "0005_gerbang2"
branch_labels = None
depends_on = None

REFERENCE_STATUS = sa.Enum(
    ReferenceStatus,
    name="reference_status",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)
MONITORING_ALERT_KIND = sa.Enum(
    MonitoringAlertKind,
    name="monitoring_alert_kind",
    native_enum=False,
    create_constraint=True,
    values_callable=lambda items: [item.value for item in items],
)


def upgrade() -> None:
    op.create_table(
        "monitoring_jobs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "reference_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("references.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_status", REFERENCE_STATUS, nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "project_id",
            "reference_id",
            name="uq_monitoring_jobs_project_reference",
        ),
    )
    op.create_index(
        "ix_monitoring_jobs_due",
        "monitoring_jobs",
        ["next_run_at"],
        postgresql_where=sa.text("is_active = true"),
        sqlite_where=sa.text("is_active = true"),
    )

    op.create_table(
        "monitoring_alerts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "reference_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("references.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", MONITORING_ALERT_KIND, nullable=False),
        sa.Column("message", sa.String(500), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_monitoring_alerts_project_ack",
        "monitoring_alerts",
        ["project_id", "acknowledged_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_monitoring_alerts_project_ack", table_name="monitoring_alerts")
    op.drop_table("monitoring_alerts")
    op.drop_index("ix_monitoring_jobs_due", table_name="monitoring_jobs")
    op.drop_table("monitoring_jobs")
