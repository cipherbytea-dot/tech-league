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
    Finding,
    FindingStatus,
    Project,
    ProjectStatus,
    Reference,
    ReferenceStatus,
    Role,
    Run,
    RunEvent,
    RunStatus,
    Severity,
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


DEMO_FINDINGS: tuple[dict[str, object], ...] = (
    {
        "code": "MARGIN_KIRI_MIN",
        "title": "Margin kiri kurang dari 3 cm",
        "description": "Panduan menetapkan margin kiri minimal 3 cm; naskah memakai 2,54 cm.",
        "severity": "penggugur",
        "confidence": "pasti",
        "evidence": {
            "guide_page": 12,
            "draft_page": None,
            "draft_locator": {"section": 0, "paragraph": 0, "char": 0},
            "excerpt": "Batas tepi kiri naskah 2,54 cm.",
        },
        "proposal": {"action": "set_margin", "params": {"side": "left", "cm": 3.0}},
    },
    {
        "code": "UKURAN_HURUF_BADAN",
        "title": "Ukuran huruf badan 11 pt, panduan menetapkan 12 pt",
        "description": "Seluruh paragraf badan memakai 11 pt, sedangkan panduan meminta 12 pt.",
        "severity": "penggugur",
        "confidence": "pasti",
        "evidence": {
            "guide_page": 13,
            "draft_page": None,
            "draft_locator": {"section": 1, "paragraph": 3, "char": 0},
            "excerpt": "Huruf badan naskah 11 pt.",
        },
        "proposal": {"action": "set_font_size", "params": {"pt": 12}},
    },
    {
        "code": "SITASI_TANPA_RUJUKAN",
        "title": "Tiga sitasi tidak memiliki entri daftar pustaka",
        "description": "Sitasi (Hidayat, 2023) dan dua lainnya tidak ditemukan di daftar pustaka.",
        "severity": "penggugur",
        "confidence": "pasti",
        "evidence": {
            "guide_page": 15,
            "draft_page": None,
            "draft_locator": {"section": 2, "paragraph": 1, "char": 120},
            "excerpt": "…(Hidayat, 2023)…",
        },
        "proposal": None,
    },
    {
        "code": "SPASI_BARIS",
        "title": "Spasi baris 1,15, panduan menetapkan 1,5",
        "description": "Paragraf badan memakai spasi 1,15 sepanjang naskah.",
        "severity": "catatan",
        "confidence": "pasti",
        "evidence": {
            "guide_page": 13,
            "draft_page": None,
            "draft_locator": {"section": 1, "paragraph": 0, "char": 0},
            "excerpt": "Spasi baris naskah 1,15.",
        },
        "proposal": {"action": "set_line_spacing", "params": {"value": 1.5}},
    },
    {
        "code": "GAYA_SITASI_CAMPUR",
        "title": "Gaya sitasi bercampur antara APA dan IEEE",
        "description": "Sebagian sitasi memakai kurung penulis-tahun, sebagian memakai nomor.",
        "severity": "catatan",
        "confidence": "pasti",
        "evidence": {
            "guide_page": 15,
            "draft_page": None,
            "draft_locator": {"section": 2, "paragraph": 4, "char": 0},
            "excerpt": "…[4]…(Sari & Putra, 2024)…",
        },
        "proposal": {"action": "normalize_citation_style", "params": {"style": "apa"}},
    },
    {
        "code": "BAGIAN_METODE_RINGKAS",
        "title": "Bagian metode belum menjelaskan rancangan analisis data",
        "description": "Panduan meminta langkah analisis; bagian metode berhenti pada pengumpulan data.",
        "severity": "catatan",
        "confidence": "model",
        "evidence": {
            "guide_page": 9,
            "draft_page": None,
            "draft_locator": {"section": 3, "paragraph": 2, "char": 0},
            "excerpt": "Data dianalisis secara deskriptif.",
        },
        "proposal": None,
    },
    {
        "code": "ANGGARAN_TANPA_RINCIAN",
        "title": "Anggaran bahan habis pakai tanpa rincian satuan",
        "description": "Tabel anggaran memuat total tanpa jumlah dan harga satuan.",
        "severity": "catatan",
        "confidence": "pasti",
        "evidence": {
            "guide_page": 18,
            "draft_page": None,
            "draft_locator": {"section": 4, "paragraph": 1, "char": 0},
            "excerpt": "Bahan habis pakai Rp7.500.000",
        },
        "proposal": None,
    },
    {
        "code": "JUDUL_TERLALU_PANJANG",
        "title": "Judul melebihi 20 kata yang disarankan panduan",
        "description": "Judul memuat 24 kata sehingga sulit dibaca pada halaman sampul.",
        "severity": "catatan",
        "confidence": "perkiraan",
        "evidence": {
            "guide_page": 6,
            "draft_page": None,
            "draft_locator": {"section": 0, "paragraph": 0, "char": 0},
            "excerpt": "Deteksi Dini Kualitas Air Tambak…",
        },
        "proposal": None,
    },
)


def reference_demo_cases() -> list[dict[str, object]]:
    """Ambil kasus referensi demo dari manifest fixtures."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = {str(item["id"]): item for item in manifest.get("reference_cases", [])}
    return [cases[case_id] for case_id in manifest.get("reference_demo", []) if case_id in cases]


async def upsert_demo_findings(
    session: AsyncSession,
    run_id: object,
    now: datetime,
) -> int:
    """Isi temuan demo Gerbang 1: tiga penggugur dan lima catatan.

    Seluruh isi sintetis. ``penggugur_open``/``catatan_open`` pada run demo
    dihitung dari daftar ini supaya panel pratinjau punya data nyata.
    """
    await session.execute(delete(Finding).where(Finding.run_id == run_id))
    for index, item in enumerate(DEMO_FINDINGS):
        session.add(
            Finding(
                id=demo_id(f"finding:{item['code']}"),
                run_id=run_id,
                code=str(item["code"]),
                title=str(item["title"]),
                description=str(item["description"]),
                severity=Severity(str(item["severity"])),
                confidence=str(item["confidence"]),
                evidence=dict(item["evidence"]),
                status=FindingStatus.OPEN,
                proposal=item.get("proposal"),
                created_at=now + timedelta(milliseconds=index),
                updated_at=now + timedelta(milliseconds=index),
            )
        )
    return len(DEMO_FINDINGS)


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
        finding_count = await upsert_demo_findings(session, run_id, now)
        reference_count = await upsert_demo_references(session, project_id, run_id, now)
        await session.commit()
        print(f"Proyek demo : {project_id} (+{extra_count} varian status)")
        print(f"Run demo    : {run_id}")
        print(f"Event       : {len(fixture['events'])}")
        print(f"Temuan      : {finding_count} baris Gerbang 1")
        print(f"Referensi   : {reference_count} entri demo")
        print(f"Login       : {PENGUSUL_EMAIL} / DEMO_PASSWORD")

    await engine.dispose()


def main() -> None:
    asyncio.run(seed())


if __name__ == "__main__":
    main()
