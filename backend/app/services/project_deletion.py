"""Penghapusan proyek dan pembersihan retensi tanpa meninggalkan berkas."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Artifact, Document, IdempotencyKey, Project, Run
from app.services.package import STORAGE_ROOT as PACKAGE_STORAGE_ROOT
from app.services.storage import default_storage_root, resolve_storage_path

logger = logging.getLogger("telisik.retention")

JOURNAL_DIR = Path(__file__).resolve().parents[2] / ".local" / "deletion-journal"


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


def _staged_target(path: Path, token: str) -> Path:
    # Token dipendekkan agar nama berkas sementara tidak melampaui MAX_PATH Windows.
    return path.with_name(f".{path.name}.pending-delete-{token[:8]}")


def _stage_files(paths: list[Path], token: str) -> list[tuple[Path, Path]]:
    """Pindahkan sementara berkas agar rollback dapat memulihkannya."""
    staged: list[tuple[Path, Path]] = []
    try:
        for path in paths:
            if not path.is_file():
                continue
            target = _staged_target(path, token)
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


def _journal_path(token: str) -> Path:
    return JOURNAL_DIR / f"{token}.json"


def _write_journal(
    token: str,
    project_id: uuid.UUID,
    run_ids: list[uuid.UUID],
    paths: list[Path],
) -> Path:
    """Catat rencana hapus sebelum berkas dipindahkan agar dapat dipulihkan."""
    JOURNAL_DIR.mkdir(parents=True, exist_ok=True)
    target = _journal_path(token)
    payload = {
        "token": token,
        "project_id": str(project_id),
        "run_ids": [str(run_id) for run_id in run_ids],
        "files": [
            {"original": str(path), "staged": str(_staged_target(path, token))}
            for path in paths
            if path.is_file()
        ],
        "created_at": datetime.now(UTC).isoformat(),
    }
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    temporary.replace(target)
    return target


def _read_journal(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.warning("Jurnal penghapusan tidak terbaca; dilewati.")
        return None
    if not isinstance(data, dict) or "project_id" not in data:
        logger.warning("Jurnal penghapusan tidak valid; dilewati.")
        return None
    return data


def _journal_entries(data: dict[str, Any]) -> list[tuple[Path, Path]]:
    entries: list[tuple[Path, Path]] = []
    for item in data.get("files", []):
        if not isinstance(item, dict):
            continue
        original = item.get("original")
        staged = item.get("staged")
        if isinstance(original, str) and isinstance(staged, str):
            entries.append((Path(original), Path(staged)))
    return entries


def _journal_run_ids(data: dict[str, Any]) -> list[uuid.UUID]:
    run_ids: list[uuid.UUID] = []
    for raw in data.get("run_ids", []):
        if not isinstance(raw, str):
            continue
        try:
            run_ids.append(uuid.UUID(raw))
        except ValueError:
            continue
    return run_ids


def _all_staged_gone(entries: list[tuple[Path, Path]]) -> bool:
    return all(not target.exists() for _original, target in entries)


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
    """Pulihkan sisa staging lama yang tidak punya jurnal agar data tidak hilang."""
    now = datetime.now(UTC).timestamp()
    restored = 0
    for root in _allowed_roots(storage_root):
        if not root.exists():
            continue
        for path in root.rglob(".*.pending-delete-*"):
            if not path.is_file():
                continue
            try:
                if now - path.stat().st_mtime < minimum_age_seconds:
                    continue
                name = path.name
                if not name.startswith(".") or ".pending-delete-" not in name:
                    continue
                original_name = name[1:].split(".pending-delete-", 1)[0]
                original = path.with_name(original_name)
                if original.exists():
                    continue
                path.rename(original)
            except OSError:
                continue
            restored += 1
    return restored


async def recover_pending_deletions(
    session: AsyncSession,
    *,
    checkpointer: object | None = None,
) -> int:
    """Selesaikan atau batalkan penghapusan yang terputus karena crash."""
    if not JOURNAL_DIR.exists():
        return 0
    recovered = 0
    for journal in sorted(JOURNAL_DIR.glob("*.json")):
        data = _read_journal(journal)
        if data is None:
            continue
        try:
            project_id = uuid.UUID(str(data["project_id"]))
        except ValueError:
            logger.warning("ID proyek pada jurnal penghapusan tidak valid; dilewati.")
            continue
        entries = _journal_entries(data)
        run_ids = _journal_run_ids(data)
        exists = await session.get(Project, project_id) is not None
        try:
            if exists:
                _restore_files(entries)
                journal.unlink(missing_ok=True)
            else:
                _remove_staged_files(entries)
                await _delete_checkpoints(checkpointer, run_ids)
                if _all_staged_gone(entries):
                    journal.unlink(missing_ok=True)
        except OSError:
            logger.warning("Pemulihan jurnal penghapusan gagal; dicoba lagi nanti.")
            continue
        recovered += 1
    return recovered


def _idempotency_scopes(project_id: uuid.UUID, run_ids: list[uuid.UUID]) -> set[str]:
    scopes = {f"doc:{project_id.hex}", f"share:{project_id}"}
    for run_id in run_ids:
        scopes.update({f"final-approval:{run_id}", f"send:{run_id}"})
    return scopes


async def delete_project_data(
    session: AsyncSession,
    project: Project,
    *,
    storage_root: str | Path | None = None,
    checkpointer: object | None = None,
    require_expired_before: datetime | None = None,
) -> DeletionResult | None:
    """Hapus proyek dan seluruh berkasnya dalam satu operasi terpulihkan."""
    locked = await session.scalar(
        sa.select(Project)
        .where(Project.id == project.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked is None:
        raise ValueError("Proyek tidak ditemukan.")
    project = locked
    if require_expired_before is not None:
        expires_at = project.retention_expires_at
        if expires_at is None or _as_utc(expires_at) >= require_expired_before:
            return None
    run_ids = list(await session.scalars(sa.select(Run.id).where(Run.project_id == project.id)))
    paths = await _project_paths(session, project.id, storage_root)
    token = uuid.uuid4().hex
    _write_journal(token, project.id, run_ids, paths)
    try:
        staged = _stage_files(paths, token)
    except BaseException:
        _journal_path(token).unlink(missing_ok=True)
        raise
    try:
        await session.delete(project)
        scopes = _idempotency_scopes(project.id, run_ids)
        await session.execute(sa.delete(IdempotencyKey).where(IdempotencyKey.scope.in_(scopes)))
        await session.commit()
    except asyncio.CancelledError:
        await session.rollback()
        _restore_files(staged)
        _journal_path(token).unlink(missing_ok=True)
        raise
    except Exception:
        await session.rollback()
        _restore_files(staged)
        _journal_path(token).unlink(missing_ok=True)
        raise
    files_deleted = _remove_staged_files(staged)
    try:
        await _delete_checkpoints(checkpointer, run_ids)
    except Exception:
        logger.warning("Penghapusan checkpoint tertunda; akan dicoba lagi nanti.")
        return DeletionResult(project.id, files_deleted, project_hash(project.id))
    if _all_staged_gone(staged):
        _journal_path(token).unlink(missing_ok=True)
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
        try:
            result = await delete_project_data(
                session,
                project,
                storage_root=storage_root,
                checkpointer=checkpointer,
                require_expired_before=moment,
            )
        except ValueError:
            continue
        if result is None:
            continue
        logger.info(
            "Proyek kedaluwarsa dihapus: hash=%s files=%s",
            result.project_hash,
            result.files_deleted,
        )
        projects_deleted += 1
        files_deleted += result.files_deleted
    return PurgeResult(projects_deleted=projects_deleted, files_deleted=files_deleted)
