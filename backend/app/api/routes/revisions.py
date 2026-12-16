"""Endpoint daftar revisi, diff terstruktur, dan unduhan berkas revisi.

Kontrak ``docs/KONTRAK_API.md`` §5.10. Hanya pemilik proyek dan peninjau yang
ditugaskan yang boleh membaca; pemilik lain ditolak ``403 FORBIDDEN``.
"""

from __future__ import annotations

import uuid
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, SessionDep, SettingsDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import Document, Project, Revision
from app.services.run_view import to_iso_z
from app.services.storage import resolve_storage_path

router = APIRouter(tags=["revisions"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


def _storage_root(settings: Any) -> str | None:
    return settings.storage_root or None


async def _load_revision_with_project(
    session: SessionDep,
    revision_id: uuid.UUID,
    user: Any,
) -> tuple[Revision, Project]:
    revision = await session.get(Revision, revision_id)
    if revision is None:
        raise ApiError(404, "NOT_FOUND", "Revisi tidak ditemukan.")
    project = await session.get(Project, revision.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    return revision, project


def _document_ref(document: Document) -> dict[str, Any]:
    return {
        "document_id": str(document.id),
        "version_label": document.version_label,
        "filename": document.original_filename,
    }


@router.get("/projects/{project_id}/revisions")
async def list_project_revisions(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar revisi proyek, terbaru lebih dulu, dengan paginasi."""
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    total = await session.scalar(
        sa.select(sa.func.count()).select_from(Revision).where(Revision.project_id == project.id)
    )
    rows = list(
        await session.scalars(
            sa.select(Revision)
            .where(Revision.project_id == project.id)
            .order_by(Revision.created_at.desc(), Revision.id.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    return {
        "items": [
            {
                "id": str(row.id),
                "run_id": str(row.run_id),
                "status": row.status.value,
                "base_document_id": str(row.base_document_id),
                "output_document_id": str(row.output_document_id),
                "created_at": to_iso_z(row.created_at),
            }
            for row in rows
        ],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


@router.get("/revisions/{revision_id}/diff")
async def get_revision_diff(
    revision_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Diff terstruktur antara dokumen dasar dan dokumen keluaran revisi."""
    revision, _project = await _load_revision_with_project(session, revision_id, user)
    base = await session.get(Document, revision.base_document_id)
    output = await session.get(Document, revision.output_document_id)
    if base is None or output is None:
        raise ApiError(404, "NOT_FOUND", "Dokumen revisi tidak ditemukan.")
    changes = revision.diff or []
    return {
        "revision_id": str(revision.id),
        "base": _document_ref(base),
        "output": _document_ref(output),
        "changes": changes,
        "summary": {
            "changed": len(changes),
            "skipped": revision.skipped_count,
            "warnings": revision.warnings_count,
        },
    }


@router.get("/revisions/{revision_id}/file")
async def download_revision_file(
    revision_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
) -> FileResponse:
    """Unduh berkas DOCX keluaran revisi; berkas asli tidak pernah disentuh."""
    revision, _project = await _load_revision_with_project(session, revision_id, user)
    output = await session.get(Document, revision.output_document_id)
    if output is None:
        raise ApiError(404, "NOT_FOUND", "Dokumen revisi tidak ditemukan.")
    path = resolve_storage_path(output.storage_key, _storage_root(settings))
    if not path.is_file():
        raise ApiError(410, "GONE", "Berkas revisi sudah dibersihkan masa simpan.")
    return FileResponse(path, media_type=output.mime_type, filename=output.original_filename)


__all__ = ["router"]
