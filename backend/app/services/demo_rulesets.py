"""Definisi ruleset demo tiga jenis proposal untuk seed dan uji.

Satu sumber kebenaran untuk ``scripts/seed_demo_run.py`` dan uji aturan.
Seluruh aturan deterministik murni: batas dan ketentuan disimpan pada
``params`` aturan sehingga layanan pemeriksa tidak menanam angka ajaib.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.db.models import CheckMethod, ProposalType, Severity


@dataclass(frozen=True)
class DemoRule:
    """Satu aturan demo yang siap dipetakan ke baris ``rules``."""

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
    """Satu skema proposal demo beserta seluruh aturannya."""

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


def _rule(
    *,
    code: str,
    title: str,
    category: str,
    requirement: str,
    severity: Severity,
    guide_page: int | None,
    params: dict[str, object],
) -> DemoRule:
    """Bentuk aturan deterministik dengan metode pasti."""
    return DemoRule(
        code=code,
        title=title,
        category=category,
        requirement=requirement,
        check_method=CheckMethod.PASTI,
        severity=severity,
        guide_page=guide_page,
        params=params,
    )


def _margin_rules(
    *,
    left_cm: float,
    right_cm: float,
    top_cm: float,
    bottom_cm: float,
) -> list[DemoRule]:
    """Empat aturan batas bawah margin per sisi halaman."""
    specs = (
        ("MARGIN_KIRI_MIN", "Margin kiri", left_cm),
        ("MARGIN_KANAN_MIN", "Margin kanan", right_cm),
        ("MARGIN_ATAS_MIN", "Margin atas", top_cm),
        ("MARGIN_BAWAH_MIN", "Margin bawah", bottom_cm),
    )
    return [
        _rule(
            code=code,
            title=f"{label} minimal {_decimal_label(value)} cm",
            category="format",
            requirement=f"{label} naskah minimal {_decimal_label(value)} cm.",
            severity=Severity.PENGGUGUR,
            guide_page=12,
            params={"min_cm": value},
        )
        for code, label, value in specs
    ]


def _layout_rules(
    *,
    left_cm: float,
    right_cm: float,
    top_cm: float,
    bottom_cm: float,
    font_family: str,
    font_size_pt: float,
    line_spacing: float,
) -> list[DemoRule]:
    """Aturan tata letak: margin, ukuran huruf, jenis huruf, dan spasi."""
    rules = _margin_rules(
        left_cm=left_cm,
        right_cm=right_cm,
        top_cm=top_cm,
        bottom_cm=bottom_cm,
    )
    rules.extend(
        [
            _rule(
                code="FONT_SIZE",
                title=f"Ukuran huruf badan {font_size_pt:g} pt",
                category="format",
                requirement=f"Ukuran huruf badan proposal {font_size_pt:g} pt.",
                severity=Severity.PENGGUGUR,
                guide_page=13,
                params={"pt": font_size_pt},
            ),
            _rule(
                code="FONT_NAME",
                title=f"Jenis huruf badan {font_family}",
                category="format",
                requirement=f"Badan proposal memakai huruf {font_family}.",
                severity=Severity.CATATAN,
                guide_page=13,
                params={"family": font_family},
            ),
            _rule(
                code="LINE_SPACING",
                title=f"Spasi baris {_decimal_label(line_spacing)}",
                category="format",
                requirement=f"Spasi baris naskah {_decimal_label(line_spacing)}.",
                severity=Severity.PENGGUGUR,
                guide_page=13,
                params={"value": line_spacing},
            ),
        ]
    )
    return rules


def _title_rule(max_title_words: int) -> DemoRule:
    return _rule(
        code="MAX_TITLE_WORDS",
        title=f"Judul maksimum {max_title_words} kata",
        category="format",
        requirement=f"Judul usulan maksimum {max_title_words} kata.",
        severity=Severity.CATATAN,
        guide_page=6,
        params={"max_words": max_title_words},
    )


def _format_rules(
    *,
    margin_left_cm: float,
    margin_right_cm: float,
    margin_top_cm: float,
    margin_bottom_cm: float,
    font_family: str,
    font_size_pt: float,
    citation_style: str = "APA",
    line_spacing: float = 1.5,
    max_title_words: int = 20,
) -> tuple[DemoRule, ...]:
    """Susun sepuluh aturan format dan sitasi untuk skema penelitian."""
    rules = _layout_rules(
        left_cm=margin_left_cm,
        right_cm=margin_right_cm,
        top_cm=margin_top_cm,
        bottom_cm=margin_bottom_cm,
        font_family=font_family,
        font_size_pt=font_size_pt,
        line_spacing=line_spacing,
    )
    rules.extend(
        [
            _rule(
                code="CITATION_STYLE",
                title=f"Gaya sitasi {citation_style}",
                category="sitasi",
                requirement=f"Kutipan dan daftar pustaka memakai gaya {citation_style}.",
                severity=Severity.CATATAN,
                guide_page=15,
                params={"style": citation_style},
            ),
            _rule(
                code="MIN_REFERENCES",
                title="Daftar pustaka wajib ada",
                category="sitasi",
                requirement="Proposal memuat daftar pustaka.",
                severity=Severity.PENGGUGUR,
                guide_page=15,
                params={"min": 1},
            ),
            _title_rule(max_title_words),
        ]
    )
    return tuple(rules)


def _page_rules(max_pages: int) -> list[DemoRule]:
    """Aturan ukuran kertas A4 dan batas jumlah halaman."""
    return [
        _rule(
            code="PAPER_SIZE",
            title="Ukuran kertas A4",
            category="format",
            requirement="Naskah proposal dicetak pada kertas A4.",
            severity=Severity.PENGGUGUR,
            guide_page=12,
            params={"paper_size": "A4"},
        ),
        _rule(
            code="MAX_PAGES",
            title=f"Maksimum {max_pages} halaman",
            category="format",
            requirement=f"Proposal maksimum {max_pages} halaman.",
            severity=Severity.PENGGUGUR,
            guide_page=12,
            params={"max": max_pages},
        ),
    ]


def _pkm_structure_rules() -> list[DemoRule]:
    """Aturan struktur, sitasi, dan administrasi khusus PKM."""
    return [
        _rule(
            code="STRUCTURE_SECTIONS",
            title="Bagian wajib proposal PKM",
            category="struktur",
            requirement=(
                "Proposal memuat bagian Identitas Program, Analisis Situasi, Metode "
                "Pelaksanaan, Rencana Kegiatan, Rencana Anggaran, dan Daftar Pustaka."
            ),
            severity=Severity.PENGGUGUR,
            guide_page=8,
            params={
                "sections": [
                    "Identitas Program",
                    "Analisis Situasi",
                    "Metode Pelaksanaan",
                    "Rencana Kegiatan",
                    "Rencana Anggaran",
                    "Daftar Pustaka",
                ]
            },
        ),
        _rule(
            code="CITATION_TWO_WAY",
            title="Sitasi dua arah",
            category="sitasi",
            requirement="Setiap kutipan memiliki rujukan dan setiap rujukan dikutip.",
            severity=Severity.PENGGUGUR,
            guide_page=15,
            params={"style": "APA"},
        ),
        _rule(
            code="ADMIN_PARTNER_LETTER",
            title="Surat kesediaan mitra",
            category="administratif",
            requirement="Proposal menyertakan surat kesediaan mitra sasaran.",
            severity=Severity.PENGGUGUR,
            guide_page=20,
            params={"keywords": ["surat kesediaan mitra", "pernyataan kesediaan mitra"]},
        ),
        _rule(
            code="ADMIN_CONSENT",
            title="Persetujuan mitra",
            category="administratif",
            requirement="Proposal memuat pernyataan persetujuan mitra.",
            severity=Severity.CATATAN,
            guide_page=20,
            params={"keywords": ["persetujuan mitra", "surat persetujuan mitra"]},
        ),
    ]


def _pkm_number_rules() -> list[DemoRule]:
    """Batas anggaran, durasi, dan anggota tim khusus PKM."""
    return [
        _rule(
            code="MAX_BUDGET",
            title="Plafon anggaran PKM",
            category="angka",
            requirement="Total anggaran yang diajukan maksimum Rp50.000.000.",
            severity=Severity.PENGGUGUR,
            guide_page=18,
            params={"max_idr": 50_000_000},
        ),
        _rule(
            code="DURATION_MONTHS",
            title="Durasi pelaksanaan PKM",
            category="angka",
            requirement="Durasi pelaksanaan maksimum 8 bulan.",
            severity=Severity.PENGGUGUR,
            guide_page=18,
            params={"months": 8},
        ),
        _rule(
            code="MAX_TEAM_MEMBERS",
            title="Jumlah anggota tim maksimum",
            category="angka",
            requirement="Anggota tim maksimum 6 orang.",
            severity=Severity.PENGGUGUR,
            guide_page=16,
            params={"max_members": 6},
        ),
        _rule(
            code="MIN_TEAM_MEMBERS",
            title="Jumlah anggota tim minimum",
            category="angka",
            requirement="Anggota tim minimal 3 orang.",
            severity=Severity.CATATAN,
            guide_page=16,
            params={"min_members": 3},
        ),
        _rule(
            code="BUDGET_CONSISTENCY",
            title="Konsistensi rincian anggaran",
            category="angka",
            requirement="Jumlah rincian anggaran sama dengan total yang diajukan.",
            severity=Severity.PENGGUGUR,
            guide_page=18,
            params={},
        ),
    ]


def _pkm_rules(
    *,
    margin_left_cm: float,
    margin_right_cm: float,
    margin_top_cm: float,
    margin_bottom_cm: float,
    font_family: str,
    font_size_pt: float,
) -> tuple[DemoRule, ...]:
    """Dua puluh satu aturan PKM: format, struktur, sitasi, angka, administrasi."""
    rules = list(
        _format_rules(
            margin_left_cm=margin_left_cm,
            margin_right_cm=margin_right_cm,
            margin_top_cm=margin_top_cm,
            margin_bottom_cm=margin_bottom_cm,
            font_family=font_family,
            font_size_pt=font_size_pt,
        )
    )
    rules.extend(_page_rules(max_pages=20))
    rules.extend(_pkm_structure_rules())
    rules.extend(_pkm_number_rules())
    return tuple(rules)


def _pendidikan_structure_rules() -> list[DemoRule]:
    """Aturan struktur, CPMK, asesmen, dan modul untuk proposal Pendidikan."""
    return [
        _rule(
            code="REQUIRED_SECTIONS",
            title="Bagian wajib proposal Pendidikan",
            category="struktur",
            requirement=("Proposal memuat Identitas Mata Kuliah, CPMK, Modul, dan Asesmen."),
            severity=Severity.PENGGUGUR,
            guide_page=8,
            params={
                "sections": [
                    "Identitas Mata Kuliah",
                    "CPMK",
                    "Modul",
                    "Asesmen",
                ]
            },
        ),
        _rule(
            code="CPMK_PRESENT",
            title="Capaian pembelajaran mata kuliah",
            category="struktur",
            requirement="Proposal memuat minimal dua butir CPMK.",
            severity=Severity.PENGGUGUR,
            guide_page=9,
            params={"keyword": "CPMK", "min_items": 2},
        ),
        _rule(
            code="ASSESSMENT_PRESENT",
            title="Rencana asesmen",
            category="struktur",
            requirement="Proposal memuat rencana asesmen atau penilaian.",
            severity=Severity.PENGGUGUR,
            guide_page=10,
            params={"keywords": ["asesmen", "penilaian"]},
        ),
        _rule(
            code="MODULE_PRESENT",
            title="Rencana modul",
            category="struktur",
            requirement="Proposal memuat rencana modul atau bahan ajar.",
            severity=Severity.PENGGUGUR,
            guide_page=10,
            params={"keywords": ["modul", "bahan ajar"]},
        ),
    ]


def _pendidikan_number_rules() -> list[DemoRule]:
    """Batas angka untuk proposal Pendidikan."""
    return [
        _rule(
            code="MAX_BUDGET",
            title="Plafon anggaran Pendidikan",
            category="angka",
            requirement="Total anggaran yang diajukan maksimum Rp40.000.000.",
            severity=Severity.PENGGUGUR,
            guide_page=18,
            params={"max_idr": 40_000_000},
        ),
        _rule(
            code="DURATION_MONTHS",
            title="Durasi pelaksanaan Pendidikan",
            category="angka",
            requirement="Durasi pelaksanaan maksimum 6 bulan.",
            severity=Severity.PENGGUGUR,
            guide_page=18,
            params={"months": 6},
        ),
        _rule(
            code="MAX_TEAM_MEMBERS",
            title="Jumlah anggota tim Pendidikan",
            category="angka",
            requirement="Anggota tim maksimum 4 orang.",
            severity=Severity.CATATAN,
            guide_page=16,
            params={"max_members": 4},
        ),
        _rule(
            code="BUDGET_CONSISTENCY",
            title="Konsistensi rincian anggaran",
            category="angka",
            requirement="Jumlah rincian anggaran sama dengan total yang diajukan.",
            severity=Severity.PENGGUGUR,
            guide_page=18,
            params={},
        ),
    ]


def _pendidikan_rules(
    *,
    margin_left_cm: float,
    margin_right_cm: float,
    margin_top_cm: float,
    margin_bottom_cm: float,
    font_family: str,
    font_size_pt: float,
) -> tuple[DemoRule, ...]:
    """Delapan belas aturan Pendidikan tanpa aturan sitasi wajib."""
    rules = _layout_rules(
        left_cm=margin_left_cm,
        right_cm=margin_right_cm,
        top_cm=margin_top_cm,
        bottom_cm=margin_bottom_cm,
        font_family=font_family,
        font_size_pt=font_size_pt,
        line_spacing=1.5,
    )
    rules.extend(_page_rules(max_pages=15))
    rules.append(_title_rule(20))
    rules.extend(_pendidikan_structure_rules())
    rules.extend(_pendidikan_number_rules())
    return tuple(rules)


DEMO_RULESETS: tuple[DemoRuleset, ...] = (
    DemoRuleset(
        scheme_code="PDP-2026",
        scheme_name="Penelitian Dosen Pemula (2026)",
        institution="Kemendikbudristek",
        proposal_type=ProposalType.PENELITIAN,
        year=2026,
        deadline_days=12,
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
        scheme_code="PT-2026",
        scheme_name="Penelitian Terapan (2026)",
        institution="BRIN",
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
        scheme_name="Pengabdian kepada Masyarakat (2026)",
        institution="LPP Universitas",
        proposal_type=ProposalType.PENGABDIAN,
        year=2026,
        deadline_days=26,
        rules=_pkm_rules(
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
        scheme_name="Pendidikan (2026)",
        institution="Kemendikbudristek",
        proposal_type=ProposalType.PENDIDIKAN,
        year=2026,
        deadline_days=-11,
        rules=_pendidikan_rules(
            margin_left_cm=4.0,
            margin_right_cm=3.0,
            margin_top_cm=3.0,
            margin_bottom_cm=3.0,
            font_family="Times New Roman",
            font_size_pt=12.0,
        ),
    ),
)


def ruleset_for_scheme(scheme_code: str) -> DemoRuleset:
    """Ambil ruleset demo berdasarkan ``scheme_code``; galat bila tidak ada."""
    for item in DEMO_RULESETS:
        if item.scheme_code == scheme_code:
            return item
    raise LookupError(f"Ruleset demo {scheme_code} tidak ditemukan.")


__all__ = [
    "DEMO_RULESETS",
    "DemoRule",
    "DemoRuleset",
    "ruleset_for_scheme",
]
