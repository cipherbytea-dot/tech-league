"""Penjadwal retensi harian pukul 02.00 WIB."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from app.db.models import Project
from app.services.project_deletion import (
    purge_expired_projects,
    recover_pending_deletions,
    sweep_pending_delete_files,
)

logger = logging.getLogger("telisik.retention")
WIB = ZoneInfo("Asia/Jakarta")
RETENTION_HOUR = 2


def extend_retention(project: Project, now: datetime, days: int) -> None:
    """Perpanjang masa simpan setelah aktivitas pengguna yang sah."""
    project.retention_expires_at = now + timedelta(days=days)
    project.updated_at = now


def next_retention_run(now: datetime | None = None) -> datetime:
    """Waktu UTC untuk eksekusi retensi berikutnya pada 02.00 WIB."""
    moment = now or datetime.now(UTC)
    local = moment.astimezone(WIB)
    target = datetime.combine(local.date(), time(RETENTION_HOUR), tzinfo=WIB)
    if target <= local:
        target = datetime.combine(
            local.date() + timedelta(days=1),
            time(RETENTION_HOUR),
            tzinfo=WIB,
        )
    return target.astimezone(UTC)


async def retention_loop(
    session_factory: Any,
    *,
    storage_root: str | Path | None = None,
    checkpointer: object | None = None,
) -> None:
    """Jalankan purge saat startup lalu setiap 02.00 WIB."""
    while True:
        try:
            async with session_factory() as session:
                await recover_pending_deletions(session, checkpointer=checkpointer)
                await session.commit()
                sweep_pending_delete_files(storage_root)
                result = await purge_expired_projects(
                    session,
                    storage_root=storage_root,
                    now=datetime.now(UTC),
                    checkpointer=checkpointer,
                )
                if result.projects_deleted:
                    logger.info(
                        "Retensi selesai: projects=%s files=%s",
                        result.projects_deleted,
                        result.files_deleted,
                    )
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Pembersihan retensi gagal; dijalankan lagi nanti.")
        now = datetime.now(UTC)
        await asyncio.sleep(max(1.0, (next_retention_run(now) - now).total_seconds()))
