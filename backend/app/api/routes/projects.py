"""Endpoint proyek yang dibutuhkan panel pelacakan."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import Project
from app.services.run_view import build_project_payload

router = APIRouter(prefix="/projects", tags=["projects"])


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
