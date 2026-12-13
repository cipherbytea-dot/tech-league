"""Muat akun demo, satu proyek, run, dan riwayat event sintetis.

Dijalankan ``make seed-demo``. Data seluruhnya sintetis dan hanya untuk
pengembangan/demo panel pelacakan. Tabel dibuat bila belum ada; produksi tetap
memakai Alembic.
"""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import delete, select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.models import (  # noqa: E402
    Project,
    ProjectStatus,
    Role,
    Run,
    RunEvent,
    RunStatus,
    User,
)
from app.db.session import (  # noqa: E402
    build_engine,
    build_session_factory,
    enable_sqlite_foreign_keys,
)
from app.services.run_events import validate_event  # noqa: E402
from app.services.security import hash_password  # noqa: E402

FIXTURE = ROOT / "fixtures" / "api" / "tracking" / "demo_run.json"
NAMESPACE = uuid.UUID("3f0f8d1a-0c25-4f77-9f8e-6a1d2c3b4a59")
PENGUSUL_EMAIL = "pengusul@telisik.example"
PENINJAU_EMAIL = "peninjau@telisik.example"
WIB = ZoneInfo("Asia/Jakarta")


def deadline_after_days(now: datetime, days: int) -> datetime:
    """Tenggat pukul 23.59 WIB beberapa hari dari sekarang, disimpan UTC."""
    target = (now.astimezone(WIB) + timedelta(days=days)).date()
    local = datetime.combine(target, time(23, 59), tzinfo=WIB)
    return local.astimezone(UTC)


def demo_id(name: str) -> uuid.UUID:
    """UUID tetap supaya seed berulang tidak menggandakan baris."""
    return uuid.uuid5(NAMESPACE, name)


async def upsert_user(
    session: AsyncSession,
    *,
    email: str,
    full_name: str,
    role: Role,
    password: str,
) -> User:
    """Buat atau perbarui akun demo dengan kata sandi dari lingkungan."""
    user = await session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(id=demo_id(f"user:{email}"), email=email)
        session.add(user)
    user.full_name = full_name
    user.role = role
    user.institution = "Universitas Contoh"
    user.is_demo = True
    user.password_hash = hash_password(password)
    user.updated_at = datetime.now(UTC)
    return user


def load_fixture() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


async def seed() -> None:
    settings = load_settings()
    if not settings.demo_password:
        raise SystemExit(
            "DEMO_PASSWORD belum diisi di backend/.env. Isi dulu, lalu ulangi."
        )
    if len(settings.demo_password) < 8:
        raise SystemExit("DEMO_PASSWORD minimal 8 karakter.")

    fixture = load_fixture()
    now = datetime.now(UTC)
    engine = build_engine(settings.database_url)
    enable_sqlite_foreign_keys(engine)

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    factory = build_session_factory(engine)
    async with factory() as session:
        pengusul = await upsert_user(
            session,
            email=PENGUSUL_EMAIL,
            full_name="Rani Pengusul",
            role=Role.PENGUSUL,
            password=settings.demo_password,
        )
        peninjau = await upsert_user(
            session,
            email=PENINJAU_EMAIL,
            full_name="Dr. Bima Saputra",
            role=Role.PENINJAU,
            password=settings.demo_password,
        )

        project_id = demo_id("project:pdp-2026")
        project = await session.get(Project, project_id)
        if project is None:
            project = Project(id=project_id, owner_id=pengusul.id)
            session.add(project)
        project.reviewer_id = peninjau.id
        project.title = fixture["project"]["title"]
        project.scheme_code = fixture["project"]["scheme_code"]
        project.scheme_name = fixture["project"]["scheme_name"]
        project.institution = fixture["project"]["institution"]
        project.deadline_at = deadline_after_days(now, fixture["project"]["deadline_days"])
        project.status = ProjectStatus.NEEDS_REVISION
        project.goal = fixture["project"]["goal"]
        project.data_consent_at = now - timedelta(hours=1)
        project.retention_expires_at = now + timedelta(days=7)
        project.updated_at = now

        run_id = demo_id("run:pdp-2026-01")
        run = await session.get(Run, run_id)
        if run is None:
            run = Run(id=run_id, project_id=project_id, created_by=pengusul.id)
            session.add(run)
        run.ruleset_id = None
        run.goal = fixture["project"]["goal"]
        run.status = RunStatus(fixture["run"]["status"])
        run.plan = fixture["run"]["plan"]
        run.penggugur_open = fixture["run"]["penggugur_open"]
        run.catatan_open = fixture["run"]["catatan_open"]
        run.readiness_score = fixture["run"]["readiness_score"]
        run.error_code = None
        run.error_message = None
        run.created_at = now - timedelta(minutes=2)
        run.started_at = now - timedelta(minutes=1)
        run.finished_at = None

        await session.flush()
        await session.execute(delete(RunEvent).where(RunEvent.run_id == run_id))

        created_at = run.started_at
        for index, item in enumerate(fixture["events"], start=1):
            validate_event(
                item["payload"],
                item.get("message"),
                payload_max_bytes=settings.event_payload_max_bytes,
                message_max=settings.event_message_max,
            )
            created_at = created_at + timedelta(milliseconds=item["delay_ms"])
            session.add(
                RunEvent(
                    run_id=run_id,
                    seq=index,
                    type=item["type"],
                    tool_name=item.get("tool_name"),
                    message=item.get("message"),
                    payload=item["payload"],
                    created_at=created_at,
                )
            )

        await session.commit()
        print(f"Proyek demo : {project_id}")
        print(f"Run demo    : {run_id}")
        print(f"Event       : {len(fixture['events'])}")
        print(f"Login       : {PENGUSUL_EMAIL} / DEMO_PASSWORD")

    await engine.dispose()


def main() -> None:
    asyncio.run(seed())


if __name__ == "__main__":
    main()
