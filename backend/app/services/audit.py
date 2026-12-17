"""Jejak audit aman: hanya status, angka, dan ID yang boleh disimpan."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuditLog, User

UUID_TEXT = set("0123456789abcdefABCDEF-")
SHA256_RE_LENGTH = 64
HEX_CHARS = frozenset("0123456789abcdef")

DOCUMENT_KINDS = frozenset({"guide", "draft", "endorsement"})
MONITORING_KINDS = frozenset({"retraction", "metadata_changed", "source_unavailable"})
GATE2_DECISIONS = frozenset({"authorize", "reject"})
ERROR_CODES = frozenset(
    {
        "ALREADY_SENT",
        "APPROVAL_REQUIRED",
        "DEPENDENCY_UNAVAILABLE",
        "DOCUMENT_NOT_FOUND",
        "GATE_RESUME_FAILED",
        "INTERNAL",
        "INVALID_INPUT",
        "PARSE_FAILED",
        "POLICY_VIOLATION",
        "PROJECT_NOT_FOUND",
        "REVISION_NOT_FOUND",
        "RULESET_MISSING",
        "RULESET_NOT_FOUND",
        "RUN_NOT_ACTIVE",
        "RUN_NOT_FOUND",
        "TIMEOUT",
        "UNSUPPORTED_FORMAT",
    }
)
REASON_CODES = frozenset({"owner_request"})

METADATA_KEYS: dict[str, dict[str, str]] = {
    "project.created": {},
    "project.updated": {"changed_fields_count": "int"},
    "consent.granted": {"retention_days": "int"},
    "document.uploaded": {
        "document_id": "uuid",
        "kind": "document_kind",
        "size_bytes": "int",
    },
    "run.started": {"run_id": "uuid", "base_document_id": "uuid"},
    "run.completed": {
        "run_id": "uuid",
        "revision_id": "uuid",
        "artifact_id": "uuid",
        "finding_count": "int",
    },
    "run.failed": {"run_id": "uuid", "error_code": "error_code"},
    "run.cancelled": {"run_id": "uuid", "reason_code": "reason_code"},
    "gate1.decided": {"accepted": "int", "edited": "int", "rejected": "int"},
    "gate1_skipped_no_findings": {"run_id": "uuid"},
    "gate2.authorized": {"decision": "gate2_decision", "note_length": "int"},
    "gate2.rejected": {"decision": "gate2_decision", "note_length": "int"},
    "revision.written": {
        "revision_id": "uuid",
        "output_document_id": "uuid",
        "changed": "int",
        "skipped": "int",
        "warnings": "int",
        "original_untouched": "bool",
    },
    "package.sent": {"artifact_id": "uuid", "package_sha256": "sha256"},
    "reference.reverified": {"scheduled": "bool"},
    "monitoring.alert_created": {"kind": "monitoring_kind"},
    "monitoring.alert_acknowledged": {"kind": "monitoring_kind"},
    "share.created": {"share_id": "uuid"},
    "share.revoked": {"share_id": "uuid"},
    "artifact.report_generated": {"artifact_id": "uuid"},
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


def _is_uuid_text(value: str) -> bool:
    if not set(value) <= UUID_TEXT:
        return False
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


def _is_sha256(value: str) -> bool:
    return len(value) == SHA256_RE_LENGTH and all(ch in HEX_CHARS for ch in value)


def _safe_value(kind: str, value: Any) -> Any | None:
    """Validasi nilai metadata sesuai tipe yang diizinkan untuk medannya."""
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            return None
        return value
    if kind == "bool":
        if not isinstance(value, bool):
            return None
        return value
    if not isinstance(value, str):
        return None
    if kind == "uuid":
        return value if _is_uuid_text(value) else None
    if kind == "sha256":
        return value if _is_sha256(value) else None
    if kind == "document_kind":
        return value if value in DOCUMENT_KINDS else None
    if kind == "monitoring_kind":
        return value if value in MONITORING_KINDS else None
    if kind == "gate2_decision":
        return value if value in GATE2_DECISIONS else None
    if kind == "error_code":
        return value if value in ERROR_CODES else None
    if kind == "reason_code":
        return value if value in REASON_CODES else None
    return None


def sanitize_audit_metadata(action: str, metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Saring metadata terhadap daftar medan aman dan tipe untuk aksi tersebut."""
    schema = METADATA_KEYS.get(action)
    if not schema or not metadata:
        return {}
    clean: dict[str, Any] = {}
    for key, kind in schema.items():
        if key not in metadata:
            continue
        value = _safe_value(kind, metadata[key])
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
