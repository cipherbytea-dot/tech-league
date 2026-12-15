"""Endpoint daftar dan detail proyek untuk Beranda dan panel pelacakan."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, SessionDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import Project, ProjectStatus, Role, Run
from app.services.reference_store import counts_by_project
from app.services.run_view import build_project_payload, project_summary
from app.services.version_memory import build_timeline

router = APIRouter(prefix="/projects", tags=["projects"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


@router.get("")
async def list_projects(
    session: SessionDep,
    user: CurrentUser,
    status: ProjectStatus | None = None,
    q: str | None = Query(None, max_length=200),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar proyek sesuai peran, dengan filter status dan pencarian."""
    filters: list[Any] = []
    if user.role == Role.PENINJAU:
        filters.append(Project.reviewer_id == user.id)
    else:
        filters.append(Project.owner_id == user.id)
    if status is not None:
        filters.append(Project.status == status)

    term = (q or "").strip()
    if term:
        pattern = f"%{_escape_like(term)}%"
        filters.append(
            sa.or_(
                Project.title.ilike(pattern, escape="\\"),
                Project.scheme_name.ilike(pattern, escape="\\"),
            )
        )

    total = await session.scalar(sa.select(sa.func.count()).select_from(Project).where(*filters))
    status_order = sa.case(
        (Project.status == ProjectStatus.NEEDS_REVISION, 0),
        (Project.status == ProjectStatus.AWAITING_REVIEW, 1),
        (Project.status == ProjectStatus.CHECKING, 2),
        (Project.status == ProjectStatus.DRAFT, 3),
        (Project.status == ProjectStatus.SUBMITTED, 4),
        else_=5,
    )
    projects = list(
        await session.scalars(
            sa.select(Project)
            .where(*filters)
            .order_by(status_order, Project.deadline_at, Project.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    runs = await _latest_runs_by_project(session, [project.id for project in projects])
    counts = await counts_by_project(session, [project.id for project in projects])
    now = datetime.now(UTC)

    return {
        "items": [
            project_summary(project, runs.get(project.id), counts=counts.get(project.id), now=now)
            for project in projects
        ],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


async def _latest_runs_by_project(
    session: AsyncSession,
    project_ids: list[uuid.UUID],
) -> dict[uuid.UUID, Run]:
    """Satu kueri untuk run terbaru tiap proyek, bukan satu kueri per baris."""
    if not project_ids:
        return {}

    statement = (
        sa.select(Run)
        .where(Run.project_id.in_(project_ids))
        .order_by(Run.project_id, Run.created_at.desc(), Run.id.desc())
    )
    latest: dict[uuid.UUID, Run] = {}
    for run in await session.scalars(statement):
        latest.setdefault(run.project_id, run)
    return latest


def _escape_like(term: str) -> str:
    """Escape karakter wildcard agar pencarian diperlakukan literal."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("/{project_id}")
async def get_project(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Detail proyek untuk kepala Ruang Kerja dan panel pelacakan."""
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    return await build_project_payload(session, project, now=datetime.now(UTC))


@router.get("/{project_id}/runs")
async def list_project_runs(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Linimasa versi proyek beserta kode temuan yang sudah hilang.

    Progres dihitung dari ``findings.code``: kode yang sama dianggap isu yang
    sama (kontrak §5.11). Urutan ``created_at`` menurun, versi terbaru dulu.
    """
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    items, total = await build_timeline(session, project.id, limit=limit, offset=offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}
