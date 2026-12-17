"""Eksekusi revisi 4.1: draf dasar run dan ringkasan revisi.

Revision ID: 0008_eksekusi_revisi
Revises: 0007_buat_proyek
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0008_eksekusi_revisi"
down_revision = "0007_buat_proyek"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("runs") as batch:
        batch.add_column(
            sa.Column(
                "base_document_id",
                sa.Uuid(as_uuid=True),
                nullable=True,
            )
        )
        batch.create_foreign_key(
            "fk_runs_base_document_id_documents",
            "documents",
            ["base_document_id"],
            ["id"],
            ondelete="SET NULL",
        )
    with op.batch_alter_table("revisions") as batch:
        batch.add_column(
            sa.Column("skipped_count", sa.Integer(), nullable=False, server_default="0")
        )
        batch.add_column(
            sa.Column("warnings_count", sa.Integer(), nullable=False, server_default="0")
        )


def downgrade() -> None:
    with op.batch_alter_table("revisions") as batch:
        batch.drop_column("warnings_count")
        batch.drop_column("skipped_count")
    with op.batch_alter_table("runs") as batch:
        batch.drop_constraint("fk_runs_base_document_id_documents", type_="foreignkey")
        batch.drop_column("base_document_id")
