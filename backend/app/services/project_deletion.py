"""Penghapusan proyek dan pembersihan retensi tanpa meninggalkan berkas."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Artifact, Document, Project, Run
from app.services.package import STORAGE_ROOT as PACKAGE_STORAGE_ROOT
from app.services.storage import default_storage_root, resolve_storage_path

logger = logging.getLogger("telisik.retention")


@dataclass(frozen=True)
class DeletionResult:
    """Hasil penghapusan satu proyek."""

    project_id: uuid.UUID
    files_deleted: int
    project_hash: str


@dataclass(frozen=True)
class PurgeResult:
    """Agregat hasil pembersihan retensi."""

    projects_deleted: int = 0
    files_deleted: int = 0


def project_hash(project_id: uuid.UUID) -> str:
    """Hash stabil proyek untuk log aplikasi tanpa menyimpan ID mentah."""
    return hashlib.sha256(project_id.bytes).hexdigest()[:16]


def _as_utc(value: datetime) -> datetime:
    """Normalisasi waktu SQLite tanpa zona menjadi UTC."""
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _allowed_roots(storage_root: str | Path | None) -> list[Path]:
    roots = [default_storage_root().resolve(), PACKAGE_STORAGE_ROOT.resolve()]
    if storage_root:
        roots.append(Path(storage_root).resolve())
    return roots


def safe_storage_path(
    storage_key: str,
    storage_root: str | Path | None,
) -> Path | None:
    """Kembalikan path hanya bila berada di akar penyimpanan yang diizinkan."""
    path = resolve_storage_path(storage_key, storage_root).resolve()
    for root in _allowed_roots(storage_root):
        try:
            path.relative_to(root)
        except ValueError:
            continue
        return path
    return None


async def _project_paths(
    session: AsyncSession,
    project_id: uuid.UUID,
    storage_root: str | Path | None,
) -> list[Path]:
    """Kumpulkan path dokumen dan artifact milik satu proyek."""
    paths: set[Path] = set()
    documents = await session.scalars(sa.select(Document).where(Document.project_id == project_id))
    artifacts = await session.scalars(sa.select(Artifact).where(Artifact.project_id == project_id))
    for row in (*documents, *artifacts):
        path = safe_storage_path(row.storage_key, storage_root)
        if path is not None:
            paths.add(path)
    return sorted(paths, key=str)


def _stage_files(paths: list[Path], token: str) -> list[tuple[Path, Path]]:
    """Pindahkan sementara berkas agar rollback dapat memulihkannya."""
    staged: list[tuple[Path, Path]] = []
    try:
        for path in paths:
            if not path.is_file():
                continue
            target = path.with_name(f".{path.name}.pending-delete-{token}")
            path.rename(target)
            staged.append((path, target))
    except OSError:
        _restore_files(staged)
        raise
    return staged


def _restore_files(staged: list[tuple[Path, Path]]) -> None:
    for original, target in staged:
        if target.exists() and not original.exists():
            target.rename(original)


def _remove_staged_files(staged: list[tuple[Path, Path]]) -> int:
    removed = 0
    for _original, target in staged:
        if not target.exists():
            continue
        try:
            target.unlink()
        except OSError:
            logger.warning("Berkas tertunda tidak dapat dihapus; akan disapu berikutnya.")
            continue
        removed += 1
    return removed


async def _delete_checkpoints(checkpointer: object | None, run_ids: list[uuid.UUID]) -> None:
    """Hapus state jeda LangGraph yang mungkin memuat cuplikan proposal."""
    if checkpointer is None:
        return
    for run_id in run_ids:
        delete_async = getattr(checkpointer, "adelete_thread", None)
        if delete_async is not None:
            await delete_async(str(run_id))
            continue
        delete_sync = getattr(checkpointer, "delete_thread", None)
        if delete_sync is not None:
            delete_sync(str(run_id))


def sweep_pending_delete_files(
    storage_root: str | Path | None = None,
    *,
    minimum_age_seconds: int = 3600,
) -> int:
    """Hapus sisa staging yang tertua dari proses penghapusan sebelumnya."""
    now = datetime.now(UTC).timestamp()
    removed = 0
    for root in _allowed_roots(storage_root):
        if not root.exists():
            continue
        for path in root.rglob(".*.pending-delete-*"):
            if not path.is_file():
                continue
            try:
                if now - path.stat().st_mtime < minimum_age_seconds:
                    continue
                path.unlink()
            except OSError:
                continue
            removed += 1
    return removed


async def delete_project_data(
    session: AsyncSession,
    project: Project,
    *,
    storage_root: str | Path | None = None,
    checkpointer: object | None = None,
) -> DeletionResult:
    """Hapus proyek dan seluruh berkasnya dalam satu operasi terpulihkan."""
    locked = await session.scalar(
        sa.select(Project).where(Project.id == project.id).with_for_update()
    )
    if locked is None:
        raise ValueError("Proyek tidak ditemukan.")
    project = locked
    run_ids = list(await session.scalars(sa.select(Run.id).where(Run.project_id == project.id)))
    paths = await _project_paths(session, project.id, storage_root)
    token = uuid.uuid4().hex
    staged = _stage_files(paths, token)
    try:
        await _delete_checkpoints(checkpointer, run_ids)
        await session.delete(project)
        await session.commit()
    except asyncio.CancelledError:
        await session.rollback()
        _restore_files(staged)
        raise
    except Exception:
        await session.rollback()
        _restore_files(staged)
        raise
    files_deleted = _remove_staged_files(staged)
    return DeletionResult(project.id, files_deleted, project_hash(project.id))


async def purge_expired_projects(
    session: AsyncSession,
    *,
    storage_root: str | Path | None = None,
    now: datetime | None = None,
    checkpointer: object | None = None,
) -> PurgeResult:
    """Hapus proyek yang masa simpannya sudah berakhir; aman dipanggil ulang."""
    moment = now or datetime.now(UTC)
    projects = list(
        await session.scalars(
            sa.select(Project)
            .where(
                Project.retention_expires_at.is_not(None),
                Project.retention_expires_at < moment,
            )
            .with_for_update()
        )
    )
    projects_deleted = 0
    files_deleted = 0
    for project in projects:
        await session.refresh(project)
        expires_at = project.retention_expires_at
        if expires_at is None or _as_utc(expires_at) >= moment:
            continue
        result = await delete_project_data(
            session,
            project,
            storage_root=storage_root,
            checkpointer=checkpointer,
        )
        logger.info(
            "Proyek kedaluwarsa dihapus: hash=%s files=%s",
            result.project_hash,
            result.files_deleted,
        )
        projects_deleted += 1
        files_deleted += result.files_deleted
    return PurgeResult(projects_deleted=projects_deleted, files_deleted=files_deleted)
