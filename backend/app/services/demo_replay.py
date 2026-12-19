"""Putar ulang skenario demo sebagai run baru.

Kenapa run baru: penomoran ``seq`` unik per run. Menghapus riwayat lalu menulis
ulang dari 1 akan membuat klien yang sudah memegang ``seq`` 30 mengabaikan semua
event berikutnya dan panel membeku. Karena itu setiap putar ulang menutup run
lama (dengan event status) lalu membuka run baru yang penomorannya mulai dari 1.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.db.models import (
    ACTIVE_RUN_STATUSES,
    Project,
    ProjectStatus,
    Run,
    RunStatus,
)
from app.db.session import (
    build_engine,
    build_session_factory,
    enable_sqlite_foreign_keys,
)
from app.services.demo_data import PROJECT_ID, load_fixture
from app.services.run_events import RunEventBroker, append_event

SleepFn = Callable[[float], Awaitable[None]]

CANCEL_MESSAGE = "Diganti oleh putar ulang demo."
FINAL_STATUS_FALLBACK = RunStatus.AWAITING_APPROVAL
MAX_PAUSE_FACTOR = 10.0


class DemoNotSeeded(RuntimeError):
    """Proyek demo belum ada; ``make seed-demo`` harus dijalankan lebih dulu."""


async def replay_demo(
    settings: Settings,
    *,
    speed: float = 1.0,
    sleep: SleepFn = asyncio.sleep,
) -> uuid.UUID:
    """Buat run demo baru, alirkan seluruh event, lalu tutup dengan status akhir."""
    fixture = load_fixture()
    pause_factor = 1.0 / min(max(speed, 0.1), MAX_PAUSE_FACTOR)
    engine = build_engine(settings.database_url)
    enable_sqlite_foreign_keys(engine)
    factory = build_session_factory(engine)
    broker = RunEventBroker()
    try:
        run_id = await _open_run(factory, broker, fixture)
        await _emit_events(factory, broker, run_id, fixture, settings, pause_factor, sleep)
        await _close_run(factory, run_id, fixture)
        return run_id
    finally:
        await engine.dispose()


async def _open_run(
    factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    fixture: dict[str, Any],
) -> uuid.UUID:
    """Tutup run demo yang masih aktif, lalu buat run baru yang bersih."""
    async with factory() as session:
        project = await session.get(Project, PROJECT_ID)
        if project is None:
            raise DemoNotSeeded("Proyek demo belum ada. Jalankan `make seed-demo` lebih dulu.")

        active = (
            await session.scalars(
                sa.select(Run).where(
                    Run.project_id == project.id,
                    Run.status.in_(ACTIVE_RUN_STATUSES),
                )
            )
        ).all()
        for old in active:
            old.status = RunStatus.CANCELLED
            old.finished_at = datetime.now(UTC)
            await append_event(
                session,
                broker,
                old.id,
                "status",
                message=CANCEL_MESSAGE,
                payload={"status": RunStatus.CANCELLED.value},
            )

        project.status = ProjectStatus.CHECKING
        now = datetime.now(UTC)
        run = Run(
            id=uuid.uuid4(),
            project_id=project.id,
            goal=project.goal or fixture["project"]["goal"],
            status=RunStatus.RUNNING,
            plan=[{**step, "status": "pending"} for step in fixture["run"]["plan"]],
            penggugur_open=0,
            catatan_open=0,
            readiness_score=None,
            created_by=project.owner_id,
            started_at=now,
            created_at=now,
        )
        session.add(run)
        await session.commit()
        return run.id


async def _emit_events(
    factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    run_id: uuid.UUID,
    fixture: dict[str, Any],
    settings: Settings,
    pause_factor: float,
    sleep: SleepFn,
) -> None:
    """Tulis event satu per satu dengan jeda, seperti agen sungguhan."""
    for item in fixture["events"]:
        await sleep((item["delay_ms"] / 1000) * pause_factor)
        async with factory() as session:
            await append_event(
                session,
                broker,
                run_id,
                item["type"],
                tool_name=item.get("tool_name"),
                message=item.get("message"),
                payload=item["payload"],
                payload_max_bytes=settings.event_payload_max_bytes,
                message_max=settings.event_message_max,
            )


async def _close_run(
    factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    fixture: dict[str, Any],
) -> None:
    """Samakan status akhir run dan proyek dengan skenario fixture."""
    async with factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return
        run.status = _final_status(fixture)
        run.plan = fixture["run"]["plan"]
        run.penggugur_open = fixture["run"]["penggugur_open"]
        run.catatan_open = fixture["run"]["catatan_open"]
        run.readiness_score = fixture["run"]["readiness_score"]
        run.finished_at = datetime.now(UTC)

        project = await session.get(Project, run.project_id)
        if project is not None:
            project.status = ProjectStatus.NEEDS_REVISION
        await session.commit()


def _final_status(fixture: dict[str, Any]) -> RunStatus:
    try:
        return RunStatus(fixture["run"]["status"])
    except ValueError:
        return FINAL_STATUS_FALLBACK
