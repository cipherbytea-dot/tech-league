"""Jejak audit aman: hanya status, angka, dan ID yang boleh disimpan."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuditLog, User

SAFE_TOKEN = re.compile(r"^[a-zA-Z0-9_.:-]{1,128}$")

METADATA_KEYS: dict[str, frozenset[str]] = {
    "project.created": frozenset(),
    "project.updated": frozenset({"changed_fields_count"}),
    "consent.granted": frozenset({"retention_days"}),
    "document.uploaded": frozenset({"document_id", "kind", "size_bytes"}),
    "run.started": frozenset({"run_id", "base_document_id"}),
    "run.completed": frozenset({"run_id", "revision_id", "artifact_id", "finding_count"}),
    "run.failed": frozenset({"run_id", "error_code"}),
    "run.cancelled": frozenset({"run_id", "reason_code"}),
    "gate1.decided": frozenset({"accepted", "edited", "rejected"}),
    "gate1_skipped_no_findings": frozenset({"run_id"}),
    "gate2.authorized": frozenset({"decision", "note_length"}),
    "gate2.rejected": frozenset({"decision", "note_length"}),
    "revision.written": frozenset(
        {
            "revision_id",
            "output_document_id",
            "changed",
            "skipped",
            "warnings",
            "original_untouched",
        }
    ),
    "package.sent": frozenset({"artifact_id", "package_sha256"}),
    "reference.reverified": frozenset({"scheduled"}),
    "monitoring.alert_created": frozenset({"kind"}),
    "monitoring.alert_acknowledged": frozenset({"kind"}),
    "share.created": frozenset({"share_id"}),
    "share.revoked": frozenset({"share_id"}),
    "artifact.report_generated": frozenset({"artifact_id"}),
}

ALLOWED_ACTIONS = frozenset(METADATA_KEYS)
ALLOWED_TARGET_TYPES = frozenset(
    {
        "approval",
        "artifact",
        "document",
        "finding",
        "monitoring_alert",
        "package",
        "project",
        "reference",
        "revision",
        "run",
        "share",
    }
)


def _safe_value(value: Any) -> Any | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, str) and SAFE_TOKEN.fullmatch(value):
        return value
    return None


def sanitize_audit_metadata(action: str, metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Saring metadata terhadap daftar medan aman untuk aksi tersebut."""
    allowed = METADATA_KEYS.get(action, frozenset())
    if not allowed or not metadata:
        return {}
    clean: dict[str, Any] = {}
    for key in allowed:
        if key not in metadata:
            continue
        value = _safe_value(metadata[key])
        if value is not None:
            clean[key] = value
    return clean


def record_audit(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    action: str,
    target_type: str | None = None,
    target_id: uuid.UUID | None = None,
    actor_id: uuid.UUID | None = None,
    run_id: uuid.UUID | None = None,
    metadata: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> AuditLog:
    """Tambah satu baris audit dengan metadata tersanitasi."""
    row = AuditLog(
        project_id=project_id,
        run_id=run_id,
        actor_id=actor_id,
        action=action,
        target_type=target_type if target_type in ALLOWED_TARGET_TYPES else None,
        target_id=target_id,
        metadata_=sanitize_audit_metadata(action, metadata),
        created_at=now or datetime.now(UTC),
    )
    session.add(row)
    return row


async def actor_map(
    session: AsyncSession,
    actor_ids: set[uuid.UUID],
) -> dict[uuid.UUID, User]:
    """Ambil data aktor audit yang dibutuhkan dalam satu kueri."""
    if not actor_ids:
        return {}
    rows = await session.scalars(sa.select(User).where(User.id.in_(actor_ids)))
    return {row.id: row for row in rows}


def actor_payload(actor: User | None) -> dict[str, Any]:
    """Bentuk aktor audit; aktor sistem memakai nilai eksplisit."""
    if actor is None:
        return {"id": None, "full_name": "Sistem Telisik", "role": None}
    return {
        "id": str(actor.id),
        "full_name": actor.full_name,
        "role": actor.role.value,
    }
