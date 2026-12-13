"""Putar ulang event demo ke basis data dengan jeda agar panel terlihat hidup.

Dijalankan dari terminal lain saat backend hidup::

    cd backend && uv run python ../scripts/replay_run_events.py --clear

Alat demo, bukan endpoint produksi. Event masuk lewat jalur tulis yang sama
dengan agen, sehingga koneksi SSE yang sudah terbuka ikut menerimanya.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import delete  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.db.models import Project, ProjectStatus, Run, RunEvent, RunStatus  # noqa: E402
from app.db.session import (  # noqa: E402
    build_engine,
    build_session_factory,
    enable_sqlite_foreign_keys,
)
from app.services.run_events import RunEventBroker, append_event  # noqa: E402

FIXTURE = ROOT / "fixtures" / "api" / "tracking" / "demo_run.json"
NAMESPACE = uuid.UUID("3f0f8d1a-0c25-4f77-9f8e-6a1d2c3b4a59")
RUN_ID = uuid.uuid5(NAMESPACE, "run:pdp-2026-01")


def load_fixture() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


async def replay(clear: bool, speed: float) -> None:
    settings = load_settings()
    fixture = load_fixture()
    engine = build_engine(settings.database_url)
    enable_sqlite_foreign_keys(engine)
    factory = build_session_factory(engine)
    broker = RunEventBroker()

    async with factory() as session:
        run = await session.get(Run, RUN_ID)
        if run is None:
            raise SystemExit("Run demo belum ada. Jalankan make seed-demo dulu.")
        project = await session.get(Project, run.project_id)

        if clear:
            await session.execute(delete(RunEvent).where(RunEvent.run_id == RUN_ID))
            run.status = RunStatus.RUNNING
            run.plan = [
                {**step, "status": "pending"} for step in fixture["run"]["plan"]
            ]
            run.finished_at = None
            run.started_at = datetime.now(UTC)
            if project is not None:
                project.status = ProjectStatus.CHECKING
            await session.commit()
            print("Riwayat event dibersihkan; run dimulai ulang.")

        for item in fixture["events"]:
            pause = (item["delay_ms"] / 1000) / max(speed, 0.1)
            await asyncio.sleep(pause)
            await append_event(
                session,
                broker,
                RUN_ID,
                item["type"],
                tool_name=item.get("tool_name"),
                message=item.get("message"),
                payload=item["payload"],
                payload_max_bytes=settings.event_payload_max_bytes,
                message_max=settings.event_message_max,
            )

        run = await session.get(Run, RUN_ID)
        if run is not None:
            run.status = RunStatus(fixture["run"]["status"])
            run.plan = fixture["run"]["plan"]
            run.finished_at = datetime.now(UTC)
            if project is not None:
                project.status = ProjectStatus.NEEDS_REVISION
            await session.commit()

    await engine.dispose()
    print("Putar ulang selesai.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--clear",
        action="store_true",
        help="hapus riwayat lama dan mulai dari status running",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="pengali kecepatan; 2 berarti dua kali lebih cepat",
    )
    args = parser.parse_args()
    asyncio.run(replay(clear=args.clear, speed=args.speed))


if __name__ == "__main__":
    main()
