"""Endpoint pemantauan pascapengajuan (subfase 4.5).

Kontrak ``docs/KONTRAK_API.md`` §5.11 dan §6.13. Pemantauan hanya untuk proyek
terkirim yang sudah diotorisasi lewat Gerbang 2, bersifat baca-saja, dan tidak
membuka gerbang baru. Pengusul pemilik proyek menjalankan pemeriksaan segera
atau mengakui peringatan; peninjau hanya boleh membaca.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Request, Response

from app.api.deps import CurrentUser, SessionDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import MonitoringAlert, Project, ProjectStatus
from app.services.monitoring import (
    DEFAULT_INTERVAL_HOURS,
    acknowledge_alert,
    project_monitoring,
    run_due_jobs,
)

router = APIRouter(tags=["monitoring"])


@router.get("/projects/{project_id}/monitoring")
async def get_monitoring(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Daftar job dan peringatan pemantauan satu proyek."""
    project = await _load_project(session, project_id, user)
    return await project_monitoring(session, project.id)


@router.post("/projects/{project_id}/monitoring/run-now", status_code=202)
async def run_monitoring_now(
    project_id: uuid.UUID,
    request: Request,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Jalankan pemeriksaan pemantauan segera untuk demo.

    Hanya pemilik proyek terkirim. Respons memuat angka sebenarnya karena
    pemeriksaan berjalan sinkron di proses yang sama (catatan implementasi
    kontrak §5.11).
    """
    project = await _load_project(session, project_id, user)
    _require_owner(project, user)
    if project.status != ProjectStatus.SUBMITTED:
        raise ApiError(
            409,
            "APPROVAL_REQUIRED",
            "Pemantauan hanya untuk proyek yang sudah terkirim dan diotorisasi.",
        )
    crossref = getattr(request.app.state, "crossref", None)
    if crossref is None:
        raise ApiError(503, "DEPENDENCY_UNAVAILABLE", "Klien metadata belum siap.")

    result = await run_due_jobs(
        request.app.state.session_factory,
        crossref,
        project_id=project_id,
        now=datetime.now(UTC),
        interval_hours=DEFAULT_INTERVAL_HOURS,
    )
    return {
        "project_id": str(project_id),
        "status": "completed",
        "checked": result.checked,
        "alerts_created": result.alerts_created,
    }


@router.post("/monitoring-alerts/{alert_id}/acknowledge", status_code=204)
async def acknowledge_monitoring_alert(
    alert_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> Response:
    """Pengusul pemilik proyek mengakui satu peringatan pemantauan."""
    alert = await session.get(MonitoringAlert, alert_id)
    if alert is None:
        raise ApiError(404, "NOT_FOUND", "Peringatan pemantauan tidak ditemukan.")
    project = await _load_project(session, alert.project_id, user)
    _require_owner(project, user)
    await acknowledge_alert(session, alert, actor_id=user.id)
    await session.commit()
    return Response(status_code=204)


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


def _require_owner(project: Project, user: CurrentUser) -> None:
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang boleh mengubah pemantauan.")
