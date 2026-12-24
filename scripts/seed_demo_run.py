"""Muat akun demo, satu proyek, run, dan riwayat event sintetis.

Dijalankan ``make seed-demo``. Data seluruhnya sintetis dan hanya untuk
pengembangan/demo panel pelacakan. Skema selalu dimigrasikan lewat Alembic
sebelum data dimuat, sama seperti ``make migrate``.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import delete, select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.db.models import (  # noqa: E402
    Approval,
    ApprovalDecision,
    ApprovalTarget,
    Artifact,
    ArtifactKind,
    AuditLog,
    CheckMethod,
    Document,
    DocumentKind,
    ExtractionStrategy,
    Finding,
    FindingStatus,
    MonitoringAlert,
    MonitoringAlertKind,
    MonitoringJob,
    Project,
    ProjectStatus,
    ProposalType,
    Reference,
    ReferenceStatus,
    Revision,
    RevisionStatus,
    Role,
    Rule,
    Ruleset,
    RulesetStatus,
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
from app.services.audit import record_audit  # noqa: E402
from app.services.demo_data import (  # noqa: E402
    PENELITI_EMAIL,
    PROJECT_ID,
    SEED_RUN_ID,
    demo_id,
    load_fixture,
)
from app.services.reference_verification import (  # noqa: E402
    ReferenceQuery,
    metadata_match,
)
from app.services.report_pdf import render_audit_report  # noqa: E402
from app.services.run_events import validate_event  # noqa: E402
from app.services.security import hash_password  # noqa: E402
from app.services.storage import resolve_storage_path  # noqa: E402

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
        "status": ProjectStatus.CHECKING,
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
    now: datetime,
) -> int:
    """Proyek demo dengan status berbeda agar Beranda punya semua varian."""
    for item in EXTRA_PROJECTS:
        project_id = demo_id(f"project:{item['key']}")
        project = await session.get(Project, project_id)
        if project is None:
            project = Project(id=project_id, owner_id=owner.id)
            session.add(project)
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
        run.ruleset_id = _ruleset_id(
            item["scheme_code"],
            _deadline_year(now, item["deadline_days"]),
        )
        run.status = RunStatus.COMPLETED
        run.plan = []
        run.penggugur_open = item["penggugur_open"]
        run.catatan_open = item["catatan_open"]
        run.readiness_score = item["readiness_score"]
        run.created_at = now - timedelta(days=1)
        run.started_at = now - timedelta(days=1)
        run.finished_at = now - timedelta(hours=23)
    return len(EXTRA_PROJECTS)


@dataclass(frozen=True)
class DemoRule:
    code: str
    title: str
    category: str
    requirement: str
    check_method: CheckMethod
    severity: Severity
    guide_page: int | None
    params: dict[str, object]


@dataclass(frozen=True)
class DemoRuleset:
    scheme_code: str
    scheme_name: str
    institution: str
    proposal_type: ProposalType
    year: int
    deadline_days: int
    rules: tuple[DemoRule, ...]


def _decimal_label(value: float) -> str:
    """Tampilkan angka desimal dengan koma sesuai penulisan Indonesia."""
    return f"{value:g}".replace(".", ",")


def _rupiah_label(value: int) -> str:
    """Tampilkan nominal rupiah dengan titik pemisah ribuan."""
    return f"Rp{value:,}".replace(",", ".")


def _rule(
    *,
    code: str,
    title: str,
    category: str,
    severity: Severity,
    params: dict[str, object],
    requirement: str | None = None,
) -> DemoRule:
    """Bentuk satu aturan panduan dengan halaman tabel dan metode pasti."""
    text = requirement or title
    return DemoRule(
        code=code,
        title=title,
        category=category,
        requirement=text,
        check_method=CheckMethod.PASTI,
        severity=severity,
        guide_page=3,
        params=params,
    )


def _format_rules(
    *,
    margin_left_cm: float,
    margin_right_cm: float,
    margin_top_cm: float,
    margin_bottom_cm: float,
    font_family: str,
    font_size_pt: float,
    paper_size: str = "A4",
    line_spacing: float = 1.5,
    max_pages: int = 20,
    max_title_words: int = 20,
    min_references: int = 15,
    max_budget_idr: int = 50_000_000,
    duration_months: int = 8,
    max_team_members: int = 3,
) -> tuple[DemoRule, ...]:
    """Susun delapan belas aturan panduan yang sama dengan tabel manifest."""
    margin_specs = (
        ("MARGIN_KIRI_MIN", "Margin kiri", margin_left_cm),
        ("MARGIN_ATAS_MIN", "Margin atas", margin_top_cm),
        ("MARGIN_KANAN_MIN", "Margin kanan", margin_right_cm),
        ("MARGIN_BAWAH_MIN", "Margin bawah", margin_bottom_cm),
    )
    rules: list[DemoRule] = [
        _rule(
            code="PAPER_SIZE",
            title=f"Proposal memakai kertas {paper_size}.",
            category="format",
            severity=Severity.PENGGUGUR,
            params={"paper_size": paper_size},
        ),
        *[
            _rule(
                code=code,
                title=f"{label} minimal {_decimal_label(value)} cm.",
                category="format",
                severity=Severity.PENGGUGUR,
                params={"min_cm": value},
            )
            for code, label, value in margin_specs
        ],
        _rule(
            code="FONT_NAME",
            title=f"Badan proposal memakai huruf {font_family}.",
            category="format",
            severity=Severity.PENGGUGUR,
            params={"family": font_family},
        ),
        _rule(
            code="FONT_SIZE",
            title=f"Ukuran huruf badan proposal {font_size_pt:g} pt.",
            category="format",
            severity=Severity.PENGGUGUR,
            params={"pt": font_size_pt},
        ),
        _rule(
            code="LINE_SPACING",
            title=f"Spasi baris proposal {_decimal_label(line_spacing)}.",
            category="format",
            severity=Severity.PENGGUGUR,
            params={"value": line_spacing},
        ),
        _rule(
            code="MAX_PAGES",
            title=f"Panjang proposal maksimum {max_pages} halaman.",
            category="format",
            severity=Severity.PENGGUGUR,
            params={"max": max_pages},
        ),
        _rule(
            code="MAX_TITLE_WORDS",
            title=f"Judul usulan maksimum {max_title_words} kata.",
            category="format",
            severity=Severity.CATATAN,
            params={"max_words": max_title_words},
        ),
        _rule(
            code="MIN_REFERENCES",
            title=f"Daftar pustaka paling sedikit {min_references} rujukan.",
            category="sitasi",
            severity=Severity.PENGGUGUR,
            params={"min": min_references},
        ),
        _rule(
            code="MAX_BUDGET",
            title=f"Anggaran maksimum {_rupiah_label(max_budget_idr)}.",
            category="angka",
            severity=Severity.PENGGUGUR,
            params={"max_idr": max_budget_idr},
        ),
        _rule(
            code="DURATION_MONTHS",
            title=f"Durasi pelaksanaan {duration_months} bulan.",
            category="angka",
            severity=Severity.PENGGUGUR,
            params={"months": duration_months},
        ),
        _rule(
            code="MAX_TEAM_MEMBERS",
            title=f"Anggota tim maksimum {max_team_members} orang.",
            category="angka",
            severity=Severity.PENGGUGUR,
            params={"max": max_team_members},
        ),
        _rule(
            code="BUDGET_CONSISTENCY",
            title="Rincian anggaran konsisten dengan total.",
            category="angka",
            severity=Severity.PENGGUGUR,
            params={},
        ),
        _rule(
            code="CITATION_TWO_WAY",
            title="Setiap kutipan dan rujukan harus saling cocok.",
            category="sitasi",
            severity=Severity.PENGGUGUR,
            params={},
        ),
        _rule(
            code="NUMBER_CONSISTENCY",
            title="Angka durasi, anggota, dan anggaran harus sama.",
            category="angka",
            severity=Severity.PENGGUGUR,
            params={},
        ),
        _rule(
            code="FINAL_FORMAT_PDF",
            title="Berkas akhir dikirim dalam format PDF.",
            category="administratif",
            severity=Severity.CATATAN,
            params={"format": "pdf"},
        ),
    ]
    return tuple(rules)


DEMO_DRAFT_VERSION = "v1"
DEMO_INSTITUTION = "Universitas Contoh"


def _deadline_year(now: datetime, deadline_days: int) -> int:
    """Tahun WIB dari tenggat; sama dengan ``_project_year`` di API."""
    return deadline_after_days(now, deadline_days).astimezone(WIB).year


def _ruleset_id(scheme_code: str, year: int) -> uuid.UUID:
    return demo_id(f"ruleset:{scheme_code}:{year}")


DEMO_RULESETS: tuple[DemoRuleset, ...] = (
    DemoRuleset(
        scheme_code="PDP-2026",
        scheme_name="Penelitian Dosen Pemula (2026)",
        institution=DEMO_INSTITUTION,
        proposal_type=ProposalType.PENELITIAN,
        year=2026,
        deadline_days=11,
        rules=_format_rules(
            margin_left_cm=4.0,
            margin_right_cm=3.0,
            margin_top_cm=3.0,
            margin_bottom_cm=3.0,
            font_family="Times New Roman",
            font_size_pt=12.0,
        ),
    ),
    DemoRuleset(
        scheme_code="PT-2026",
        scheme_name="Penelitian Terapan (2026)",
        institution=DEMO_INSTITUTION,
        proposal_type=ProposalType.PENELITIAN,
        year=2026,
        deadline_days=26,
        rules=_format_rules(
            margin_left_cm=2.5,
            margin_right_cm=2.0,
            margin_top_cm=2.5,
            margin_bottom_cm=2.5,
            font_family="Arial",
            font_size_pt=11.0,
        ),
    ),
    DemoRuleset(
        scheme_code="PPS-2026",
        scheme_name="Penelitian Pascasarjana (2026)",
        institution=DEMO_INSTITUTION,
        proposal_type=ProposalType.PENGABDIAN,
        year=2026,
        deadline_days=26,
        rules=_format_rules(
            margin_left_cm=4.0,
            margin_right_cm=3.0,
            margin_top_cm=4.0,
            margin_bottom_cm=3.0,
            font_family="Times New Roman",
            font_size_pt=12.0,
        ),
    ),
    DemoRuleset(
        scheme_code="PD-2026",
        scheme_name="Penelitian Dasar (2026)",
        institution=DEMO_INSTITUTION,
        proposal_type=ProposalType.PENDIDIKAN,
        year=2026,
        deadline_days=-11,
        rules=_format_rules(
            margin_left_cm=4.0,
            margin_right_cm=3.0,
            margin_top_cm=3.0,
            margin_bottom_cm=3.0,
            font_family="Times New Roman",
            font_size_pt=12.0,
        ),
    ),
)


async def upsert_rulesets(session: AsyncSession, now: datetime) -> int:
    """Buat atau segarkan ruleset aktif dengan aturan panduan per skema."""
    count = 0
    for item in DEMO_RULESETS:
        year = _deadline_year(now, item.deadline_days)
        ruleset_id = _ruleset_id(item.scheme_code, year)
        ruleset = await session.get(Ruleset, ruleset_id)
        if ruleset is None:
            ruleset = Ruleset(id=ruleset_id)
            session.add(ruleset)
        ruleset.scheme_code = item.scheme_code
        ruleset.name = item.scheme_name
        ruleset.institution = item.institution
        ruleset.proposal_type = item.proposal_type
        ruleset.year = year
        ruleset.version = 1
        ruleset.deadline_at = deadline_after_days(now, item.deadline_days)
        ruleset.status = RulesetStatus.ACTIVE
        ruleset.extraction_strategy = ExtractionStrategy.STRUCTURED
        ruleset.warnings = []
        count += 1

        await session.flush()

        # Ganti seluruh aturan lama agar seed ulang tidak menyisakan placeholder.
        await session.execute(delete(Rule).where(Rule.ruleset_id == ruleset_id))
        for rule in item.rules:
            session.add(
                Rule(
                    ruleset_id=ruleset_id,
                    code=rule.code,
                    title=rule.title,
                    category=rule.category,
                    requirement=rule.requirement,
                    check_method=rule.check_method,
                    severity=rule.severity,
                    guide_page=rule.guide_page,
                    params=rule.params,
                )
            )
    return count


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
        "description": "Panduan meminta langkah analisis; metode berhenti pada pengumpulan data.",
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
    """Isi temuan demo Persetujuan Final: tiga penggugur dan lima catatan.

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


HISTORY_CODES = {
    "v1": ("MARGIN_KIRI_MIN", "UKURAN_HURUF_BADAN", "SPASI_BARIS", "ANGGARAN_TANPA_RINCIAN"),
    "v2": ("MARGIN_KIRI_MIN", "UKURAN_HURUF_BADAN", "SPASI_BARIS"),
    "v3": ("MARGIN_KIRI_MIN",),
}
HISTORY_DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


HISTORY_DIFF = [
    {
        "finding_id": str(demo_id("history-finding:v2:UKURAN_HURUF_BADAN")),
        "element": "ukuran_huruf",
        "locator": {"section": 0},
        "before": "11 pt",
        "after": "12 pt",
        "confidence": "pasti",
    },
    {
        "finding_id": str(demo_id("history-finding:v2:SPASI_BARIS")),
        "element": "spasi_baris",
        "locator": {"section": 0},
        "before": "1.00",
        "after": "1.50",
        "confidence": "pasti",
    },
]


async def _reset_history_project(
    session: AsyncSession,
    owner: User,
    now: datetime,
) -> Project:
    """Buat atau perbarui proyek demo Riwayat."""
    project_id = demo_id("project:riwayat")
    project = await session.get(Project, project_id)
    if project is None:
        project = Project(id=project_id, owner_id=owner.id)
        session.add(project)
    project.title = "Deteksi Kualitas Air Tambak Berbasis Sensor IoT Hemat Daya"
    project.scheme_code = "PDP-2026"
    project.scheme_name = "Penelitian Dosen Pemula 2026"
    project.institution = "Universitas Contoh"
    project.deadline_at = deadline_after_days(now, 6)
    project.status = ProjectStatus.SUBMITTED
    project.goal = "Periksa proposal dan pantau daftar pustaka setelah kirim."
    project.data_consent_at = now - timedelta(days=2)
    project.retention_expires_at = now + timedelta(days=5)
    project.created_at = now - timedelta(days=3)
    project.updated_at = now - timedelta(hours=1)
    await session.flush()
    return project


async def _clear_history_children(session: AsyncSession, project_id: uuid.UUID) -> None:
    """Hapus data turunan lama sebelum membangun riwayat demo baru."""
    history_run_ids = select(Run.id).where(Run.project_id == project_id)
    await session.execute(delete(Approval).where(Approval.project_id == project_id))
    await session.execute(delete(AuditLog).where(AuditLog.project_id == project_id))
    await session.execute(delete(MonitoringJob).where(MonitoringJob.project_id == project_id))
    await session.execute(delete(MonitoringAlert).where(MonitoringAlert.project_id == project_id))
    await session.execute(delete(Revision).where(Revision.project_id == project_id))
    await session.execute(delete(Finding).where(Finding.run_id.in_(history_run_ids)))
    await session.execute(delete(Reference).where(Reference.project_id == project_id))
    await session.execute(delete(RunEvent).where(RunEvent.run_id.in_(history_run_ids)))
    await session.execute(delete(Document).where(Document.project_id == project_id))
    await session.execute(delete(Run).where(Run.project_id == project_id))


async def _create_history_documents(
    session: AsyncSession,
    project: Project,
    owner: User,
    now: datetime,
) -> dict[str, Document]:
    """Buat tiga dokumen draf dengan label versi v1, v2, dan v3."""
    fixture_docx = (ROOT / "fixtures" / "drafts" / "proposal_fiktif_v1.docx").read_bytes()
    fixture_sha256 = hashlib.sha256(fixture_docx).hexdigest()
    documents: dict[str, Document] = {}
    for index, label in enumerate(("v1", "v2", "v3"), start=1):
        document = Document(
            id=demo_id(f"history-document:{label}"),
            project_id=project.id,
            kind=DocumentKind.DRAFT,
            version_label=label,
            original_filename=f"Proposal_PDP2026_{label}_Final.docx",
            mime_type=HISTORY_DOCX_MIME,
            size_bytes=len(fixture_docx),
            sha256=fixture_sha256,
            storage_key=f"projects/{project.id}/draft/history_{label}.docx",
            uploaded_by=owner.id,
            created_at=now - timedelta(days=3) + timedelta(hours=index),
        )
        documents[label] = document
        session.add(document)
    await session.flush()
    return documents


async def _write_history_documents(
    documents: dict[str, Document], storage_root: str | None
) -> None:
    """Tulis berkas draf sintetis pada lokasi لكل dokumen."""
    fixture_docx = (ROOT / "fixtures" / "drafts" / "proposal_fiktif_v1.docx").read_bytes()
    for document in documents.values():
        path = resolve_storage_path(document.storage_key, storage_root or None)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(fixture_docx)


async def _create_history_runs(
    session: AsyncSession,
    project: Project,
    owner: User,
    now: datetime,
    documents: dict[str, Document],
) -> dict[str, Run]:
    """Buat run selesai untuk setiap versi dokumen."""
    runs: dict[str, Run] = {}
    for index, label in enumerate(("v1", "v2", "v3"), start=1):
        codes = HISTORY_CODES[label]
        run = Run(
            id=demo_id(f"history-run:{label}"),
            project_id=project.id,
            base_document_id=documents[label].id,
            goal=project.goal,
            status=RunStatus.COMPLETED,
            plan=[],
            penggugur_open=sum(1 for code in codes if code != "SPASI_BARIS"),
            catatan_open=sum(1 for code in codes if code == "SPASI_BARIS"),
            readiness_score=100 - 20 * sum(1 for code in codes if code != "SPASI_BARIS"),
            created_by=owner.id,
            started_at=now - timedelta(days=3) + timedelta(hours=index),
            finished_at=now - timedelta(days=3) + timedelta(hours=index, minutes=5),
            created_at=now - timedelta(days=3) + timedelta(hours=index),
        )
        runs[label] = run
        session.add(run)
    await session.flush()
    return runs


async def _create_history_findings(session: AsyncSession, runs: dict[str, Run]) -> None:
    """Buat temuan sintetis yang menunjukkan perbaikan antarversi."""
    for label, codes in HISTORY_CODES.items():
        for code in codes:
            status = FindingStatus.OPEN if label == "v3" else FindingStatus.FIXED
            session.add(
                Finding(
                    id=demo_id(f"history-finding:{label}:{code}"),
                    run_id=runs[label].id,
                    code=code,
                    title=f"Temuan demo {code}",
                    description="Temuan format sintetis untuk demo Riwayat.",
                    severity=(Severity.CATATAN if code == "SPASI_BARIS" else Severity.PENGGUGUR),
                    confidence="pasti",
                    evidence={"guide_page": 8, "draft_page": None},
                    status=status,
                    proposal=None,
                    created_at=runs[label].created_at,
                    updated_at=runs[label].created_at,
                )
            )


async def _create_history_revision(
    session: AsyncSession,
    project: Project,
    runs: dict[str, Run],
    documents: dict[str, Document],
    now: datetime,
) -> Revision:
    """Buat revisi v2 menuju v3 beserta diff format yang disetujui."""
    revision = Revision(
        id=demo_id("history-revision:v2-v3"),
        project_id=project.id,
        run_id=runs["v3"].id,
        base_document_id=documents["v2"].id,
        output_document_id=documents["v3"].id,
        status=RevisionStatus.APPROVED,
        diff=HISTORY_DIFF,
        skipped_count=0,
        warnings_count=1,
        approved_at=now - timedelta(hours=2),
        created_at=now - timedelta(hours=2),
    )
    session.add(revision)
    await session.flush()
    return revision


def _history_approval(
    project_id: uuid.UUID,
    run_id: uuid.UUID,
    *,
    gate: int,
    actor: User,
    role: Role,
    target_type: ApprovalTarget,
    target_id: uuid.UUID | None,
    decision: ApprovalDecision,
    created_at: datetime,
) -> Approval:
    """Bentuk satu keputusan Persetujuan Final demo."""
    return Approval(
        id=demo_id(f"history-approval:final{gate}"),
        project_id=project_id,
        run_id=run_id,
        gate=gate,
        actor_id=actor.id,
        actor_role=role,
        target_type=target_type,
        target_id=target_id,
        decision=decision,
        created_at=created_at,
    )


async def _create_history_approvals(
    session: AsyncSession,
    runs: dict[str, Run],
    owner: User,
    now: datetime,
) -> None:
    """Buat keputusan Persetujuan Final untuk demo."""
    run = runs["v3"]
    session.add(
        _history_approval(
            run.project_id,
            run.id,
            gate=1,
            actor=owner,
            role=Role.PENELITI,
            target_type=ApprovalTarget.FINDING,
            target_id=demo_id("history-finding:v3:MARGIN_KIRI_MIN"),
            decision=ApprovalDecision.ACCEPT,
            created_at=now - timedelta(hours=3),
        )
    )


def _history_reference(
    project: Project,
    run: Run,
    *,
    key: str,
    status: ReferenceStatus,
    source: VerifiedVia,
    index: int,
    now: datetime,
) -> Reference:
    """Bentuk satu referensi demo dengan status kanonik."""
    raw_text = f"Referensi demo riwayat {index}"
    return Reference(
        id=demo_id(f"history-reference:{key}"),
        project_id=project.id,
        run_id=run.id,
        raw_text=raw_text,
        raw_hash=hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
        doi=None,
        title=f"Artikel demo riwayat {index}",
        authors="Tim Demo",
        year=2025,
        journal="Jurnal Demo",
        status=status,
        verified_via=source,
        metadata_match=None,
        retraction_note="Ditarik oleh penerbit." if status == ReferenceStatus.PROBLEM else None,
        checked_at=now - timedelta(hours=1),
        created_at=now - timedelta(days=1),
        updated_at=now - timedelta(hours=1),
    )


async def _create_history_references(
    session: AsyncSession,
    project: Project,
    runs: dict[str, Run],
    now: datetime,
) -> list[Reference]:
    """Buat tiga status referensi untuk join dengan pemantauan."""
    reference_rows = (
        ("verified", ReferenceStatus.VERIFIED, VerifiedVia.DOAJ),
        ("review", ReferenceStatus.REVIEW, VerifiedVia.CROSSREF),
        ("problem", ReferenceStatus.PROBLEM, VerifiedVia.CROSSREF),
    )
    references: list[Reference] = []
    for index, (key, status, source) in enumerate(reference_rows, start=1):
        reference = _history_reference(
            project,
            runs["v3"],
            key=key,
            status=status,
            source=source,
            index=index,
            now=now,
        )
        references.append(reference)
        session.add(reference)
    await session.flush()
    return references


async def _create_history_monitoring(
    session: AsyncSession,
    project: Project,
    references: list[Reference],
    now: datetime,
) -> None:
    """Buat job pemantauan dan satu alert penarikan."""
    for reference in references:
        session.add(
            MonitoringJob(
                id=demo_id(f"history-monitoring-job:{reference.id}"),
                project_id=project.id,
                reference_id=reference.id,
                next_run_at=now + timedelta(hours=5),
                last_run_at=now - timedelta(hours=1),
                last_status=reference.status,
                is_active=reference.status != ReferenceStatus.PROBLEM,
                created_at=now - timedelta(days=1),
            )
        )
    session.add(
        MonitoringAlert(
            id=demo_id("history-monitoring-alert:retraction"),
            project_id=project.id,
            reference_id=references[-1].id,
            kind=MonitoringAlertKind.RETRACTION,
            message="Artikel ditarik oleh penerbit.",
            acknowledged_at=None,
            created_at=now - timedelta(hours=1),
        )
    )


async def _create_history_audit(
    session: AsyncSession,
    project: Project,
    owner: User,
    runs: dict[str, Run],
    documents: dict[str, Document],
    now: datetime,
) -> None:
    """Buat jejak audit lifecycle sintetis untuk proyek demo."""
    audit_specs = (
        ("project.created", owner.id, "project", project.id, now - timedelta(days=3)),
        ("consent.granted", owner.id, "project", project.id, now - timedelta(days=3)),
        ("document.uploaded", owner.id, "document", documents["v3"].id, now - timedelta(days=2)),
        ("run.started", owner.id, "run", runs["v3"].id, now - timedelta(days=2)),
        ("final_approval.decided", owner.id, "run", runs["v3"].id, now - timedelta(hours=3)),
        ("run.completed", None, "run", runs["v3"].id, now - timedelta(hours=2)),
    )
    for action, actor_id, target_type, target_id, created_at in audit_specs:
        record_audit(
            session,
            project_id=project.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            actor_id=actor_id,
            run_id=runs["v3"].id if target_type == "run" else None,
            now=created_at,
        )
    await session.flush()


async def _upsert_history_report(
    session: AsyncSession,
    project: Project,
    run: Run,
    revision: Revision,
    now: datetime,
    storage_root: str | None,
) -> None:
    """Buat atau perbarui lampiran PDF dengan jalur stabil."""
    artifact_id = demo_id("history-report-artifact")
    artifact = await session.get(Artifact, artifact_id)
    report_data = await render_audit_report(session, project, run, revision)
    storage_key = f"projects/{project.id}/artifacts/history-report.pdf"
    report_path = resolve_storage_path(storage_key, storage_root or None)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_bytes(report_data)
    if artifact is None:
        session.add(
            Artifact(
                id=artifact_id,
                project_id=project.id,
                run_id=run.id,
                kind=ArtifactKind.REPORT_PDF,
                storage_key=storage_key,
                sha256=hashlib.sha256(report_data).hexdigest(),
                size_bytes=len(report_data),
                created_at=now,
            )
        )
        return
    artifact.run_id = run.id
    artifact.kind = ArtifactKind.REPORT_PDF
    artifact.storage_key = storage_key
    artifact.sha256 = hashlib.sha256(report_data).hexdigest()
    artifact.size_bytes = len(report_data)
    artifact.created_at = now


async def upsert_history_project(
    session: AsyncSession,
    owner: User,
    now: datetime,
    storage_root: str | None,
) -> uuid.UUID:
    """Buat proyek demo dengan tiga versi, audit, revisi, monitoring, dan PDF."""
    project = await _reset_history_project(session, owner, now)
    await _clear_history_children(session, project.id)
    documents = await _create_history_documents(session, project, owner, now)
    await _write_history_documents(documents, storage_root or None)
    runs = await _create_history_runs(session, project, owner, now, documents)
    await _create_history_findings(session, runs)
    revision = await _create_history_revision(session, project, runs, documents, now)
    await _create_history_approvals(session, runs, owner, now)
    references = await _create_history_references(session, project, runs, now)
    await _create_history_monitoring(session, project, references, now)
    await _create_history_audit(session, project, owner, runs, documents, now)
    await _upsert_history_report(session, project, runs["v3"], revision, now, storage_root or None)
    return project.id


async def upsert_demo_draft(
    session: AsyncSession,
    project: Project,
    owner: User,
    now: datetime,
    storage_root: str | None,
) -> Document:
    """Buat dokumen draf demo dari berkas DOCX sintetis di ``fixtures/``."""
    data = (ROOT / "fixtures" / "drafts" / "proposal_fiktif_v1.docx").read_bytes()
    storage_key = f"projects/{project.id}/draft/proposal_v1.docx"
    document = await session.get(Document, demo_id("demo-document:v1"))
    if document is None:
        document = await session.scalar(
            select(Document).where(
                Document.project_id == project.id,
                Document.kind == DocumentKind.DRAFT,
                Document.version_label == DEMO_DRAFT_VERSION,
            )
        )
    if document is None:
        document = Document(
            id=demo_id("demo-document:v1"),
            project_id=project.id,
            kind=DocumentKind.DRAFT,
            version_label=DEMO_DRAFT_VERSION,
        )
        session.add(document)
    document.original_filename = "proposal_v1.docx"
    document.mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    document.size_bytes = len(data)
    document.sha256 = hashlib.sha256(data).hexdigest()
    document.storage_key = storage_key
    document.uploaded_by = owner.id
    document.created_at = now - timedelta(minutes=3)
    path = resolve_storage_path(storage_key, storage_root or None)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    await session.flush()
    return document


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

    factory = build_session_factory(engine)
    async with factory() as session:
        peneliti = await upsert_user(
            session,
            email=PENELITI_EMAIL,
            full_name="Rani Peneliti",
            role=Role.PENELITI,
            password=settings.demo_password,
        )

        project_id = PROJECT_ID
        project = await session.get(Project, project_id)
        if project is None:
            project = Project(id=project_id, owner_id=peneliti.id)
            session.add(project)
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
        await session.flush()

        demo_draft = await upsert_demo_draft(
            session,
            project,
            peneliti,
            now,
            settings.storage_root or None,
        )
        run_id = SEED_RUN_ID
        run = await session.get(Run, run_id)
        if run is None:
            run = Run(
                id=run_id,
                project_id=project_id,
                created_by=peneliti.id,
                goal=fixture["project"]["goal"],
            )
            session.add(run)
        run.goal = fixture["project"]["goal"]
        await session.execute(delete(Run).where(Run.project_id == project_id, Run.id != run_id))
        run.ruleset_id = _ruleset_id(
            project.scheme_code,
            _deadline_year(now, fixture["project"]["deadline_days"]),
        )
        run.base_document_id = demo_draft.id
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

        extra_count = await upsert_extra_projects(session, peneliti, now)
        ruleset_count = await upsert_rulesets(session, now)
        finding_count = await upsert_demo_findings(session, run_id, now)
        reference_count = await upsert_demo_references(session, project_id, run_id, now)
        history_project_id = await upsert_history_project(
            session,
            peneliti,
            now,
            settings.storage_root or None,
        )
        await session.commit()
        print(f"Proyek demo : {project_id} (+{extra_count} varian status)")
        print(f"Ruleset     : {ruleset_count} skema aktif")
        print(f"Run demo    : {run_id}")
        print(f"Event       : {len(fixture['events'])}")
        print(f"Temuan      : {finding_count} baris Persetujuan Final")
        print(f"Referensi   : {reference_count} entri demo")
        print(f"Riwayat     : {history_project_id} (v1->v3 + PDF)")
        print(f"Login       : {PENELITI_EMAIL} / DEMO_PASSWORD")

    await engine.dispose()


def run_migrations() -> None:
    config = Config(str(ROOT / "backend" / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "backend" / "migrations"))
    command.upgrade(config, "head")


def main() -> None:
    run_migrations()
    asyncio.run(seed())


if __name__ == "__main__":
    main()
