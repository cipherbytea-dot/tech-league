"""Endpoint temuan tunggal (kontrak ``docs/KONTRAK_API.md`` §5.7).

Hanya pemilik proyek terkait yang boleh membuka satu temuan. Bukti halaman
panduan/draf dan potongan teks disertakan untuk pemilik.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep, ensure_run_access
from app.api.errors import ApiError
from app.db.models import Finding, Project, Run
from app.services.finding_store import finding_payload

router = APIRouter(prefix="/findings", tags=["findings"])


@router.get("/{finding_id}")
async def get_finding(
    finding_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Satu temuan beserta buktinya; akses mengikuti proyek induk run-nya."""
    finding = await session.get(Finding, finding_id)
    if finding is None:
        raise ApiError(404, "NOT_FOUND", "Temuan tidak ditemukan.")
    run = await session.get(Run, finding.run_id)
    project = await session.get(Project, run.project_id) if run is not None else None
    if run is None or project is None:
        raise ApiError(404, "NOT_FOUND", "Temuan tidak ditemukan.")
    ensure_run_access(run, project, user)
    return finding_payload(finding)
