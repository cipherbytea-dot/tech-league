"""Endpoint daftar dan unduh artifact proyek."""

from __future__ import annotations

import uuid
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, SessionDep, SettingsDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import Artifact, ArtifactKind, Project
from app.services.project_deletion import safe_storage_path
from app.services.run_view import to_iso_z

router = APIRouter(tags=["artifacts"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MEDIA_TYPES = {
    ArtifactKind.REVISION_DOCX: (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ),
    ArtifactKind.REPORT_PDF: "application/pdf",
    ArtifactKind.PACKAGE_ZIP: "application/zip",
}


@router.get("/projects/{project_id}/artifacts")
async def list_project_artifacts(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar artifact keluaran proyek, terbaru lebih dulu."""
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    total = await session.scalar(
        sa.select(sa.func.count()).select_from(Artifact).where(Artifact.project_id == project.id)
    )
    rows = list(
        await session.scalars(
            sa.select(Artifact)
            .where(Artifact.project_id == project.id)
            .order_by(Artifact.created_at.desc(), Artifact.id.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    return {
        "items": [
            {
                "id": str(row.id),
                "run_id": str(row.run_id) if row.run_id else None,
                "kind": row.kind.value,
                "sha256": row.sha256,
                "size_bytes": row.size_bytes,
                "created_at": to_iso_z(row.created_at),
            }
            for row in rows
        ],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


@router.get("/artifacts/{artifact_id}/file")
async def download_artifact(
    artifact_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
) -> FileResponse:
    """Unduh artifact hanya untuk anggota proyek."""
    artifact = await session.get(Artifact, artifact_id)
    if artifact is None:
        raise ApiError(404, "NOT_FOUND", "Artifact tidak ditemukan.")
    project = await session.get(Project, artifact.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    path = safe_storage_path(artifact.storage_key, settings.storage_root or None)
    if path is None or not path.is_file():
        raise ApiError(410, "GONE", "Berkas artifact sudah dibersihkan masa simpan.")
    filename = f"paket_{artifact.run_id}.zip" if artifact.run_id else "paket.zip"
    if artifact.kind == ArtifactKind.REPORT_PDF:
        filename = "Lampiran_Riwayat_Audit.pdf"
    elif artifact.kind == ArtifactKind.REVISION_DOCX:
        filename = "revisi.docx"
    return FileResponse(
        path,
        media_type=MEDIA_TYPES[artifact.kind],
        filename=filename,
    )
