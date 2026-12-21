"""Penjadwalan eksekusi graf LangGraph untuk run baru (fire-and-forget).

Endpoint ``POST /projects/{id}/runs`` mengembalikan ``202 queued`` lalu
menjadwalkan graf di latar belakang. Kegagalan graf dicatat sebagai run
``failed`` beserta event ``error`` dan ``status``, tanpa membawa isi proposal ke
log. Risiko yatim bila proses mati dicatat di ``Revisi_PLAN.md``.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.graph import graph_config
from app.db.models import TERMINAL_RUN_STATUSES, Run, RunStatus
from app.services.run_events import record_event

logger = logging.getLogger("telisik.agent.runner")
INTERNAL_ERROR = "INTERNAL"
FAILURE_MESSAGE = "Pemeriksaan gagal dijalankan."


async def mark_run_failed(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
) -> None:
    """Tandai run gagal dan catat event galat bila masih aktif."""
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None or run.status in TERMINAL_RUN_STATUSES:
            return
        now = datetime.now(UTC)
        run.status = RunStatus.FAILED
        run.error_code = INTERNAL_ERROR
        run.error_message = FAILURE_MESSAGE
        run.finished_at = now
        await record_event(
            session,
            run,
            "error",
            message=FAILURE_MESSAGE,
            payload={"code": INTERNAL_ERROR},
            now=now,
        )
        await record_event(
            session,
            run,
            "status",
            message=FAILURE_MESSAGE,
            payload={"status": RunStatus.FAILED.value},
            now=now,
        )
        await session.commit()


async def execute_run_graph(
    graph: Any,
    run_id: str | uuid.UUID,
    *,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Jalankan graf untuk satu run; galat dicatat, tidak dilempar ke pemanggil."""
    identifier = str(run_id)
    try:
        await graph.ainvoke({"run_id": identifier}, graph_config(identifier))
    except Exception as error:  # noqa: BLE001 - penjadwal latar belakang tidak boleh crash
        logger.error(
            "Eksekusi graf gagal: run_id=%s error=%s",
            identifier,
            type(error).__name__,
        )
        await mark_run_failed(session_factory, uuid.UUID(identifier))


def schedule_run_graph(
    app_state: Any,
    graph: Any,
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
) -> asyncio.Task[None]:
    """Buat tugas latar belakang dan simpan referensinya di ``app.state``."""
    task = asyncio.create_task(execute_run_graph(graph, run_id, session_factory=session_factory))
    tasks: set[asyncio.Task[None]] = getattr(app_state, "background_tasks", None)
    if tasks is None:
        tasks = set()
        app_state.background_tasks = tasks
    tasks.add(task)
    task.add_done_callback(tasks.discard)
    return task


__all__ = [
    "execute_run_graph",
    "mark_run_failed",
    "schedule_run_graph",
]
