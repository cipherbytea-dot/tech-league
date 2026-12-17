"""Endpoint unggah, daftar, dan unduh dokumen proyek (kontrak §5.5)."""

from __future__ import annotations

import hashlib
import io
import re
import uuid
import zipfile
from datetime import timedelta
from pathlib import Path
from typing import Annotated, Any

import sqlalchemy as sa
from fastapi import APIRouter, File, Form, Header, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, NowDep, SessionDep, SettingsDep, ensure_project_access
from app.api.errors import ApiError
from app.config import Settings
from app.db.models import Document, DocumentKind, Project, User
from app.services.audit import record_audit
from app.services.idempotency import (
    normalize_key,
    recall,
    remember,
    request_fingerprint,
)
from app.services.run_view import document_summary, to_iso_z
from app.services.storage import remove_storage_file, resolve_storage_path, write_storage_file

router = APIRouter(tags=["documents"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_NOTE_CHARS = 1000
MAX_FILENAME_CHARS = 255
MAX_VERSION_CHARS = 20
VERSION_PATTERN = re.compile(r"^v[1-9][0-9]*$")
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_MIME = "application/pdf"
DATA_POLICY_RESTRICTED = (
    "Unggahan ditutup pada lingkungan data sintetis; muat data lewat make seed."
)


def _require_owner(project: Project, user: User) -> None:
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang dapat mengunggah dokumen.")


async def _load_project(session: SessionDep, project_id: uuid.UUID) -> Project:
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    return project


async def _read_bounded(file: UploadFile, limit_bytes: int) -> bytes:
    data = await file.read(limit_bytes + 1)
    await file.close()
    if len(data) > limit_bytes:
        raise ApiError(
            413,
            "FILE_TOO_LARGE",
            "Berkas melebihi batas ukuran unggahan.",
            details={"max_mb": limit_bytes // (1024 * 1024)},
        )
    return data


def _validate_docx(data: bytes) -> None:
    if not data.startswith(b"PK\x03\x04"):
        raise ApiError(422, "FILE_UNREADABLE", "Berkas Word tidak utuh.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            archive.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError, OSError) as error:
        raise ApiError(422, "FILE_UNREADABLE", "Berkas Word tidak dapat dibaca.") from error


def _validate_pdf(data: bytes) -> None:
    if not data.startswith(b"%PDF-"):
        raise ApiError(422, "FILE_UNREADABLE", "Berkas PDF tidak dapat dibaca.")


def _detect_upload(data: bytes, raw_filename: str, kind: DocumentKind) -> tuple[str, str]:
    filename = raw_filename.replace("\\", "/").split("/")[-1].strip()
    if not filename:
        raise ApiError(400, "VALIDATION_ERROR", "Nama berkas wajib diisi.")
    if len(filename) > MAX_FILENAME_CHARS:
        raise ApiError(400, "VALIDATION_ERROR", "Nama berkas terlalu panjang.")
    suffix = Path(filename).suffix.casefold()
    allowed = {".pdf"} if kind == DocumentKind.ENDORSEMENT else {".docx", ".pdf"}
    if suffix not in allowed:
        raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE", "Format berkas tidak didukung.")
    if suffix == ".docx":
        _validate_docx(data)
        return filename, DOCX_MIME
    _validate_pdf(data)
    return filename, PDF_MIME


def _normalize_version(raw: str | None, kind: DocumentKind) -> str | None:
    label = (raw or "").strip() or None
    if kind == DocumentKind.DRAFT:
        if label is None:
            raise ApiError(400, "VALIDATION_ERROR", "version_label wajib untuk draf.")
        if len(label) > MAX_VERSION_CHARS or not VERSION_PATTERN.fullmatch(label):
            raise ApiError(
                400,
                "VALIDATION_ERROR",
                "version_label draf harus berformat v1, v2, ...",
            )
        return label
    if label is not None and len(label) > MAX_VERSION_CHARS:
        raise ApiError(400, "VALIDATION_ERROR", "version_label maksimum 20 karakter.")
    return label


def _normalize_note(raw: str | None) -> str | None:
    note = (raw or "").strip() or None
    if note is not None and len(note) > MAX_NOTE_CHARS:
        raise ApiError(400, "VALIDATION_ERROR", "Catatan maksimum 1000 karakter.")
    return note


def _storage_root(settings: Settings) -> str | Path | None:
    return settings.storage_root or None


def _upload_response(document: Document) -> dict[str, Any]:
    return {
        "id": str(document.id),
        "project_id": str(document.project_id),
        "kind": document.kind.value,
        "version_label": document.version_label,
        "original_filename": document.original_filename,
        "mime_type": document.mime_type,
        "size_bytes": document.size_bytes,
        "sha256": document.sha256,
        "storage_key": document.storage_key,
        "created_at": to_iso_z(document.created_at),
    }


@router.post("/projects/{project_id}/documents", status_code=201)
async def upload_document(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    now: NowDep,
    file: Annotated[UploadFile, File()],
    kind: Annotated[DocumentKind, Form()],
    version_label: Annotated[str | None, Form()] = None,
    note: Annotated[str | None, Form()] = None,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
) -> JSONResponse:
    """Unggah berkas panduan/draf/pengesahan dengan idempotensi dan validasi magic bytes."""
    key = normalize_key(idempotency_key)
    project = await _load_project(session, project_id)
    _require_owner(project, user)
    if settings.llm_data_policy.strip().lower() == "synthetic_only":
        raise ApiError(403, "DATA_POLICY_RESTRICTED", DATA_POLICY_RESTRICTED)
    if project.data_consent_at is None:
        raise ApiError(409, "CONSENT_REQUIRED", "Persetujuan pemrosesan data belum diberikan.")

    limit_bytes = settings.max_upload_mb * 1024 * 1024
    data = await _read_bounded(file, limit_bytes)
    filename, mime_type = _detect_upload(data, file.filename or "", kind)
    normalized_version = _normalize_version(version_label, kind)
    normalized_note = _normalize_note(note)
    digest = hashlib.sha256(data).hexdigest()

    scope = f"doc:{project_id.hex}"
    fingerprint = request_fingerprint(
        scope,
        {
            "kind": kind.value,
            "sha256": digest,
            "version_label": normalized_version,
            "note": normalized_note,
            "original_filename": filename,
        },
    )
    replay = await recall(session, key, scope, fingerprint)
    if replay is not None:
        return JSONResponse(status_code=replay["status"], content=replay["body"])

    duplicate = await session.scalar(
        sa.select(Document.id).where(
            Document.project_id == project.id,
            Document.kind == kind,
            Document.sha256 == digest,
        )
    )
    if duplicate is not None:
        raise ApiError(409, "DUPLICATE_DOCUMENT", "Berkas yang sama sudah pernah diunggah.")

    document_id = uuid.uuid4()
    suffix = Path(filename).suffix.casefold()
    storage_key = f"projects/{project.id}/{kind.value}/{document_id}{suffix}"
    root = _storage_root(settings)
    try:
        write_storage_file(storage_key, data, root)
    except OSError as error:
        raise ApiError(503, "DEPENDENCY_UNAVAILABLE", "Penyimpanan berkas gagal.") from error

    project.retention_expires_at = now + timedelta(days=settings.data_retention_days)
    project.updated_at = now
    document = Document(
        id=document_id,
        project_id=project.id,
        kind=kind,
        version_label=normalized_version,
        original_filename=filename,
        mime_type=mime_type,
        size_bytes=len(data),
        sha256=digest,
        storage_key=storage_key,
        note=normalized_note,
        uploaded_by=user.id,
        created_at=now,
    )
    body = _upload_response(document)
    session.add(document)
    record_audit(
        session,
        project_id=project.id,
        action="document.uploaded",
        target_type="document",
        target_id=document.id,
        actor_id=user.id,
        metadata={
            "document_id": str(document.id),
            "kind": kind.value,
            "size_bytes": len(data),
        },
        now=now,
    )
    remember(session, key, scope, fingerprint, 201, body)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        remove_storage_file(storage_key, root)
        raise ApiError(
            409,
            "DUPLICATE_DOCUMENT",
            "Berkas atau versi dokumen sudah ada pada proyek ini.",
        ) from error
    return JSONResponse(status_code=201, content=body)


@router.get("/projects/{project_id}/documents")
async def get_project_documents(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    kind: DocumentKind | None = None,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar dokumen proyek, urut terbaru lebih dulu, dapat difilter jenis."""
    project = await _load_project(session, project_id)
    ensure_project_access(project, user)
    filters: list[Any] = [Document.project_id == project.id]
    if kind is not None:
        filters.append(Document.kind == kind)
    total = await session.scalar(sa.select(sa.func.count()).select_from(Document).where(*filters))
    rows = (
        await session.scalars(
            sa.select(Document)
            .where(*filters)
            .order_by(Document.created_at.desc(), Document.id.desc())
            .offset(offset)
            .limit(limit)
        )
    ).all()
    return {
        "items": [document_summary(row) for row in rows],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


@router.get("/documents/{document_id}/file")
async def download_document(
    document_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
) -> FileResponse:
    """Unduh berkas asli hanya untuk pemilik atau peninjau yang ditugaskan."""
    document = await session.get(Document, document_id)
    if document is None:
        raise ApiError(404, "NOT_FOUND", "Dokumen tidak ditemukan.")
    project = await session.get(Project, document.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    path = resolve_storage_path(document.storage_key, _storage_root(settings))
    if not path.is_file():
        raise ApiError(410, "GONE", "Berkas sudah dibersihkan masa simpan.")
    return FileResponse(path, media_type=document.mime_type, filename=document.original_filename)
