"""Endpoint referensi: daftar, ringkasan status, dan rantai percobaan.

``POST /references/{id}/reverify`` hidup bersama pemantauan pascapengajuan
(subfase 4.5): permintaan menandai job ``monitoring_jobs`` agar referensi
diperiksa ulang oleh penjadwal yang sama.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import (
    AuditLog,
    Project,
    Reference,
    ReferenceStatus,
    VerificationAttempt,
)
from app.services.monitoring import request_reverification
from app.services.reference_store import (
    attempt_payload,
    counts_for_project,
    reference_payload,
)

router = APIRouter(tags=["references"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


@router.get("/projects/{project_id}/references")
async def list_references(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    status: ReferenceStatus | None = None,
    q: str | None = Query(None, max_length=300),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar referensi proyek dengan filter status dan pencarian teks."""
    await _load_project(session, project_id, user)

    filters: list[Any] = [Reference.project_id == project_id]
    if status is not None:
        filters.append(Reference.status == status)
    term = (q or "").strip()
    if term:
        pattern = f"%{_escape_like(term)}%"
        filters.append(
            sa.or_(
                Reference.raw_text.ilike(pattern, escape="\\"),
                Reference.title.ilike(pattern, escape="\\"),
            )
        )

    total = await session.scalar(sa.select(sa.func.count()).select_from(Reference).where(*filters))
    rows = list(
        await session.scalars(
            sa.select(Reference)
            .where(*filters)
            .order_by(Reference.created_at, Reference.id)
            .offset(offset)
            .limit(limit)
        )
    )
    return {
        "items": [reference_payload(row) for row in rows],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


@router.get("/projects/{project_id}/references/summary")
async def get_reference_summary(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, int]:
    """Jumlah referensi per status untuk lencana Beranda dan Ruang Kerja."""
    await _load_project(session, project_id, user)
    counts = await counts_for_project(session, project_id)
    return {
        "verified": counts.verified,
        "review": counts.review,
        "problem": counts.problem,
        "total": counts.total,
    }


@router.get("/references/{reference_id}/attempts")
async def list_attempts(
    reference_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Rantai percobaan verifikasi satu referensi, urut waktu naik."""
    reference = await session.get(Reference, reference_id)
    if reference is None:
        raise ApiError(404, "NOT_FOUND", "Referensi tidak ditemukan.")
    await _load_project(session, reference.project_id, user)

    filters = [VerificationAttempt.reference_id == reference_id]
    total = await session.scalar(
        sa.select(sa.func.count()).select_from(VerificationAttempt).where(*filters)
    )
    rows = list(
        await session.scalars(
            sa.select(VerificationAttempt)
            .where(*filters)
            .order_by(VerificationAttempt.created_at, VerificationAttempt.id)
            .offset(offset)
            .limit(limit)
        )
    )
    return {
        "items": [attempt_payload(row) for row in rows],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


@router.post("/references/{reference_id}/reverify", status_code=202)
async def reverify_reference(
    reference_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Jadwalkan verifikasi ulang satu referensi lewat antrean pemantauan."""
    reference = await session.get(Reference, reference_id)
    if reference is None:
        raise ApiError(404, "NOT_FOUND", "Referensi tidak ditemukan.")
    project = await session.get(Project, reference.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang boleh memverifikasi ulang.")

    moment = datetime.now(UTC)
    await request_reverification(session, project=project, reference=reference, now=moment)
    session.add(
        AuditLog(
            project_id=project.id,
            run_id=None,
            actor_id=user.id,
            action="reference.reverified",
            target_type="reference",
            target_id=reference.id,
            metadata_={"scheduled": True},
            created_at=moment,
        )
    )
    await session.commit()
    return {"reference_id": str(reference.id), "job_status": "queued"}


async def _load_project(
    session: SessionDep,
    project_id: uuid.UUID,
    user: CurrentUser,
) -> Project:
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    return project


def _escape_like(term: str) -> str:
    """Escape karakter wildcard agar pencarian diperlakukan literal."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
