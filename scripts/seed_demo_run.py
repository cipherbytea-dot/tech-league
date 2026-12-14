"""Muat akun demo, satu proyek, run, dan riwayat event sintetis.

Dijalankan ``make seed-demo``. Data seluruhnya sintetis dan hanya untuk
pengembangan/demo panel pelacakan. Tabel dibuat bila belum ada; produksi tetap
memakai Alembic.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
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
    Reference,
    ReferenceStatus,
    Role,
    Run,
    RunEvent,
    RunStatus,
    User,
    VerificationAttempt,
    VerifiedVia,
)
from app.db.session import (  # noqa: E402
    build_engine,
    build_session_factory,
    enable_sqlite_foreign_keys,
)
from app.services.demo_data import (  # noqa: E402
    PENGUSUL_EMAIL,
    PENINJAU_EMAIL,
    PROJECT_ID,
    SEED_RUN_ID,
    demo_id,
    load_fixture,
)
from app.services.reference_verification import (  # noqa: E402
    ReferenceQuery,
    metadata_match,
)
from app.services.run_events import validate_event  # noqa: E402
from app.services.security import hash_password  # noqa: E402

WIB = ZoneInfo("Asia/Jakarta")


def deadline_after_days(now: datetime, days: int) -> datetime:
    """Tenggat pukul 23.59 WIB beberapa hari dari sekarang, disimpan UTC."""
    target = (now.astimezone(WIB) + timedelta(days=days)).date()
    local = datetime.combine(target, time(23, 59), tzinfo=WIB)
    return local.astimezone(UTC)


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


EXTRA_PROJECTS = (
    {
        "key": "terapan",
        "title": "Optimalisasi Rantai Pasok Pangan Lokal di Wilayah Pesisir Jawa Barat",
        "scheme_code": "PT-2026",
        "scheme_name": "Penelitian Terapan 2026",
        "deadline_days": 26,
        "status": ProjectStatus.AWAITING_REVIEW,
        "penggugur_open": 0,
        "catatan_open": 2,
        "readiness_score": 90,
    },
    {
        "key": "pascasarjana",
        "title": "Model Prediksi Risiko Banjir Rob Menggunakan Citra Satelit Terbuka",
        "scheme_code": "PPS-2026",
        "scheme_name": "Penelitian Pascasarjana 2026",
        "deadline_days": 26,
        "status": ProjectStatus.NEEDS_REVISION,
        "penggugur_open": 1,
        "catatan_open": 4,
        "readiness_score": 80,
    },
    {
        "key": "dasar",
        "title": "Pemetaan Keragaman Hayati Mangrove Berbasis Analisis Akustik",
        "scheme_code": "PD-2026",
        "scheme_name": "Penelitian Dasar 2026",
        "deadline_days": -11,
        "status": ProjectStatus.SUBMITTED,
        "penggugur_open": 0,
        "catatan_open": 0,
        "readiness_score": 100,
    },
)


async def upsert_extra_projects(
    session: AsyncSession,
    owner: User,
    reviewer: User,
    now: datetime,
) -> int:
    """Proyek demo dengan status berbeda agar Beranda punya semua varian."""
    for item in EXTRA_PROJECTS:
        project_id = demo_id(f"project:{item['key']}")
        project = await session.get(Project, project_id)
        if project is None:
            project = Project(id=project_id, owner_id=owner.id)
            session.add(project)
        project.reviewer_id = reviewer.id
        project.title = item["title"]
        project.scheme_code = item["scheme_code"]
        project.scheme_name = item["scheme_name"]
        project.institution = "Universitas Contoh"
        project.deadline_at = deadline_after_days(now, item["deadline_days"])
        project.status = item["status"]
        project.goal = "Periksa proposal demo terhadap panduan skema."
        project.data_consent_at = now - timedelta(days=2)
        project.retention_expires_at = now + timedelta(days=5)
        project.created_at = now - timedelta(days=2)
        project.updated_at = now - timedelta(days=1)

        run_id = demo_id(f"run:{item['key']}-01")
        run = await session.get(Run, run_id)
        if run is None:
            run = Run(
                id=run_id,
                project_id=project_id,
                created_by=owner.id,
                goal=project.goal,
            )
            session.add(run)
        run.goal = project.goal
        await session.execute(delete(Run).where(Run.project_id == project_id, Run.id != run_id))
        run.status = RunStatus.COMPLETED
        run.plan = []
        run.penggugur_open = item["penggugur_open"]
        run.catatan_open = item["catatan_open"]
        run.readiness_score = item["readiness_score"]
        run.created_at = now - timedelta(days=1)
        run.started_at = now - timedelta(days=1)
        run.finished_at = now - timedelta(hours=23)
    return len(EXTRA_PROJECTS)


MANIFEST_PATH = ROOT / "fixtures" / "manifest.json"


def reference_demo_cases() -> list[dict[str, object]]:
    """Ambil kasus referensi demo dari manifest fixtures."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = {str(item["id"]): item for item in manifest.get("reference_cases", [])}
    return [cases[case_id] for case_id in manifest.get("reference_demo", []) if case_id in cases]


async def upsert_demo_references(
    session: AsyncSession,
    project_id: object,
    run_id: object,
    now: datetime,
) -> int:
    """Isi referensi proyek demo dari harapan fixtures, tanpa jaringan."""
    cases = reference_demo_cases()
    await session.execute(delete(Reference).where(Reference.project_id == project_id))
    for case in cases:
        expected = case["expected"]
        status = ReferenceStatus(str(expected["chain"]))
        via = expected.get("verified_via")
        query = ReferenceQuery(
            raw_text=str(case["raw_text"]),
            doi=str(case["doi"]),
            title=str(case["title"]),
            authors=str(case["authors"]),
            year=int(str(case["year"])),
            journal=str(case["journal"]),
        )
        match = expected.get("metadata_match")
        candidate = expected.get("candidate")
        if match is None and isinstance(candidate, dict):
            match = metadata_match(query, candidate)
        reference = Reference(
            id=demo_id(f"reference:{case['id']}"),
            project_id=project_id,
            run_id=run_id,
            raw_text=str(case["raw_text"]),
            raw_hash=hashlib.sha256(str(case["raw_text"]).encode("utf-8")).hexdigest(),
            doi=str(case["doi"]),
            title=str(case["title"]),
            authors=str(case["authors"]),
            year=int(str(case["year"])),
            journal=str(case["journal"]),
            status=status,
            verified_via=VerifiedVia(str(via)) if via else None,
            metadata_match=match,
            retraction_note="Ditarik oleh penerbit." if status is ReferenceStatus.PROBLEM else None,
            checked_at=now,
            created_at=now,
            updated_at=now,
        )
        session.add(reference)
        await session.flush()
        for index, attempt in enumerate(expected["attempts"]):
            session.add(
                VerificationAttempt(
                    reference_id=reference.id,
                    source=VerifiedVia(str(attempt["source"])),
                    query=str(case["doi"]),
                    found=bool(attempt["found"]),
                    http_status=attempt["http_status"],
                    error_code=attempt.get("error_code"),
                    response_excerpt={
                        "found": bool(attempt["found"]),
                        "retracted": status is ReferenceStatus.PROBLEM,
                    },
                    created_at=now + timedelta(microseconds=index),
                )
            )
    return len(cases)


async def seed() -> None:
    settings = load_settings()
    if not settings.demo_password:
        raise SystemExit("DEMO_PASSWORD belum diisi di backend/.env. Isi dulu, lalu ulangi.")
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

        project_id = PROJECT_ID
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

        run_id = SEED_RUN_ID
        run = await session.get(Run, run_id)
        if run is None:
            run = Run(
                id=run_id,
                project_id=project_id,
                created_by=pengusul.id,
                goal=fixture["project"]["goal"],
            )
            session.add(run)
        run.goal = fixture["project"]["goal"]
        await session.execute(delete(Run).where(Run.project_id == project_id, Run.id != run_id))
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

        extra_count = await upsert_extra_projects(session, pengusul, peninjau, now)
        reference_count = await upsert_demo_references(session, project_id, run_id, now)
        await session.commit()
        print(f"Proyek demo : {project_id} (+{extra_count} varian status)")
        print(f"Run demo    : {run_id}")
        print(f"Event       : {len(fixture['events'])}")
        print(f"Referensi   : {reference_count} entri demo")
        print(f"Login       : {PENGUSUL_EMAIL} / DEMO_PASSWORD")

    await engine.dispose()


def main() -> None:
    asyncio.run(seed())


if __name__ == "__main__":
    main()
