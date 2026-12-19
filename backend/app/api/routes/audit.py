"""Endpoint jejak audit proyek tanpa isi proposal."""

from __future__ import annotations

import uuid
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import AuditLog, Project
from app.services.audit import (
    ALLOWED_ACTIONS,
    ALLOWED_TARGET_TYPES,
    actor_map,
    actor_payload,
    sanitize_audit_metadata,
)
from app.services.run_view import to_iso_z

router = APIRouter(tags=["audit"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 100


@router.get("/projects/{project_id}/audit")
async def list_project_audit(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar audit proyek, terbaru lebih dulu, untuk peneliti pemilik proyek."""
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)

    safe_audit = sa.and_(
        AuditLog.project_id == project.id,
        AuditLog.action.in_(ALLOWED_ACTIONS),
    )
    total = await session.scalar(sa.select(sa.func.count()).select_from(AuditLog).where(safe_audit))
    rows = list(
        await session.scalars(
            sa.select(AuditLog)
            .where(safe_audit)
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    actors = await actor_map(session, {row.actor_id for row in rows if row.actor_id is not None})
    items = [
        {
            "id": str(row.id),
            "action": row.action,
            "actor": actor_payload(actors.get(row.actor_id) if row.actor_id else None),
            "target_type": (row.target_type if row.target_type in ALLOWED_TARGET_TYPES else None),
            "target_id": str(row.target_id) if row.target_id is not None else None,
            "metadata": sanitize_audit_metadata(row.action, row.metadata_),
            "created_at": to_iso_z(row.created_at),
        }
        for row in rows
    ]
    return {"items": items, "total": int(total or 0), "limit": limit, "offset": offset}
