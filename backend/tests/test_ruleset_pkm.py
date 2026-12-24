"""Uji ruleset PKM (pengabdian), tiga draf uji, dan aturan non-sitasi.

Deterministik, tanpa jaringan, tanpa model AI. Ruleset diambil dari
``app.services.demo_rulesets`` agar sama dengan data seed demo.
"""

from __future__ import annotations

import json
import socket
import uuid
from pathlib import Path
from typing import Any

import pytest
from conftest import FIXTURES

from app.db.models import (
    CheckMethod,
    ExtractionStrategy,
    ProposalType,
    Rule,
    Ruleset,
    RulesetStatus,
)
from app.services.compliance import check_format_compliance
from app.services.demo_rulesets import DemoRule, ruleset_for_scheme
from app.services.document_text import TextBlock
from app.services.numbers import check_number_blocks, limits_from_rules
from app.tools.check_compliance import check_compliance
from app.tools.check_numbers import check_numbers
from app.tools.crosscheck_citations import crosscheck_citations

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
SCHEME = ruleset_for_scheme("PPS-2026")
DRAFTS = {
    item["variant"]: item
    for item in MANIFEST["type_drafts"]
    if item["proposal_type"] == "pengabdian"
}


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ruleset dan pemeriksaan deterministik tidak boleh membuka soket."""

    original = socket.socket.connect

    def blocked(sock: socket.socket, address: Any, *args: object, **kwargs: object) -> Any:
        host = address[0] if isinstance(address, tuple) else None
        if host in {"127.0.0.1", "::1", "localhost"}:
            return original(sock, address)
        raise AssertionError("Uji ruleset PKM tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


def _clean_measurements() -> dict[str, Any]:
    return {
        "format": "docx",
        "page_count": 8,
        "sections": [
            {
                "index": 0,
                "page_size_cm": {"width": 21.0, "height": 29.7},
                "margins_cm": {"top": 4.0, "right": 3.0, "bottom": 3.0, "left": 4.0},
            }
        ],
        "typography": {"default_font": "Times New Roman", "default_size_pt": 12.0},
        "spacing": [{"section_index": 0, "line_spacing": 1.5}],
    }


def _rule_from_demo(item: DemoRule) -> Rule:
    return Rule(
        id=uuid.uuid4(),
        ruleset_id=uuid.uuid4(),
        code=item.code,
        title=item.title,
        category=item.category,
        requirement=item.requirement,
        check_method=item.check_method,
        severity=item.severity,
        guide_page=item.guide_page,
        params=item.params,
        is_active=True,
    )


def _rule(code: str) -> Rule:
    item = next(rule for rule in SCHEME.rules if rule.code == code)
    return _rule_from_demo(item)


def _set_margin(side: str, value: float) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["sections"][0]["margins_cm"][side] = value

    return mutate


def _set_typography(key: str, value: object) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["typography"][key] = value

    return mutate


def _set_line_spacing(value: float) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["spacing"][0]["line_spacing"] = value

    return mutate


def _set_page_size(width: float, height: float) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["sections"][0]["page_size_cm"] = {"width": width, "height": height}

    return mutate


def _set_page_count(value: int) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["page_count"] = value

    return mutate


FORMAT_CASES = (
    pytest.param("MARGIN_KIRI_MIN", _set_margin("left", 3.0), id="margin-kiri"),
    pytest.param("MARGIN_KANAN_MIN", _set_margin("right", 2.0), id="margin-kanan"),
    pytest.param("MARGIN_ATAS_MIN", _set_margin("top", 3.0), id="margin-atas"),
    pytest.param("MARGIN_BAWAH_MIN", _set_margin("bottom", 2.0), id="margin-bawah"),
    pytest.param("FONT_SIZE", _set_typography("default_size_pt", 11.0), id="ukuran-huruf"),
    pytest.param("FONT_NAME", _set_typography("default_font", "Arial"), id="jenis-huruf"),
    pytest.param("LINE_SPACING", _set_line_spacing(1.0), id="spasi-baris"),
    pytest.param("PAPER_SIZE", _set_page_size(29.7, 21.0), id="kertas-landscape"),
    pytest.param("MAX_PAGES", _set_page_count(25), id="halaman-berlebih"),
)

TEXT_CASES = (
    pytest.param("STRUCTURE_SECTIONS", id="struktur-wajib"),
    pytest.param("ADMIN_PARTNER_LETTER", id="surat-mitra"),
    pytest.param("ADMIN_CONSENT", id="persetujuan-mitra"),
)


def _draft_path(variant: str) -> Path:
    return FIXTURES / DRAFTS[variant]["path"]


NUMBER_CASES = (
    pytest.param(
        ["Durasi pelaksanaan 10 bulan."],
        "DURATION_OVER_LIMIT",
        id="durasi-melebihi",
    ),
    pytest.param(
        ["Tim terdiri atas 7 orang."],
        "MEMBER_COUNT_OUT_OF_RANGE",
        id="anggota-melebihi",
    ),
    pytest.param(
        ["Tim terdiri atas 2 orang."],
        "MEMBER_COUNT_OUT_OF_RANGE",
        id="anggota-kurang",
    ),
    pytest.param(
        [
            "Total anggaran yang diajukan Rp10.000.000.",
            "Bahan: Rp4.000.000",
            "Pelatihan: Rp3.000.000",
        ],
        "BUDGET_ITEM_MISMATCH",
        id="rincian-anggaran",
    ),
)


async def _add_ruleset(app: Any) -> str:
    ruleset = Ruleset(
        id=uuid.uuid4(),
        scheme_code=SCHEME.scheme_code,
        institution=SCHEME.institution,
        proposal_type=SCHEME.proposal_type,
        year=SCHEME.year,
        version=1,
        name=SCHEME.scheme_name,
        status=RulesetStatus.ACTIVE,
        extraction_strategy=ExtractionStrategy.STRUCTURED,
        warnings=[],
    )
    async with app.state.session_factory() as session:
        session.add(ruleset)
        await session.flush()
        for item in SCHEME.rules:
            session.add(
                Rule(
                    id=uuid.uuid4(),
                    ruleset_id=ruleset.id,
                    code=item.code,
                    title=item.title,
                    category=item.category,
                    requirement=item.requirement,
                    check_method=item.check_method,
                    severity=item.severity,
                    guide_page=item.guide_page,
                    params=item.params,
                    is_active=True,
                )
            )
        await session.commit()
    return str(ruleset.id)


async def _run_tools(app: Any, ruleset_id: str, variant: str) -> tuple[dict, dict]:
    path = _draft_path(variant)
    async with app.state.session_factory() as session:
        compliance = await check_compliance(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: path,
        )
        numbers = await check_numbers(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: path,
            proposal_type="pengabdian",
        )
    return compliance, numbers


def test_ruleset_pkm_memiliki_minimal_lima_belas_aturan_dan_kategori_lengkap() -> None:
    assert SCHEME.proposal_type == ProposalType.PENGABDIAN
    assert SCHEME.scheme_code == "PPS-2026"
    assert len(SCHEME.rules) >= 15
    assert {rule.category for rule in SCHEME.rules} == {
        "format",
        "struktur",
        "sitasi",
        "angka",
        "administratif",
    }
    codes = [rule.code for rule in SCHEME.rules]
    assert len(codes) == len(set(codes))
    assert all(rule.check_method == CheckMethod.PASTI for rule in SCHEME.rules)


def test_tiga_draf_uji_pengabdian_tersedia_di_manifest() -> None:
    assert set(DRAFTS) == {"bersih", "anggaran_melebihi", "struktur_mitra"}
    assert all((FIXTURES / item["path"]).is_file() for item in DRAFTS.values())


@pytest.mark.parametrize(("code", "mutate"), FORMAT_CASES)
def test_aturan_format_pkm_menghasilkan_temuan_saat_dilanggar(
    code: str,
    mutate: Any,
) -> None:
    measurements = _clean_measurements()
    mutate(measurements)

    result = check_format_compliance([_rule(code)], measurements)

    assert [item["code"] for item in result["findings"]] == [code]
    assert result["checked_rules"] == 1


@pytest.mark.parametrize("code", TEXT_CASES)
def test_aturan_teks_pkm_menghasilkan_temuan_saat_unsur_tidak_ada(code: str) -> None:
    blocks = [TextBlock("Draf singkat tanpa unsur administrasi.", 0, None, 0)]

    result = check_format_compliance([_rule(code)], _clean_measurements(), blocks=blocks)

    assert [item["code"] for item in result["findings"]] == [code]
    assert result["findings"][0]["confidence"] == "pasti"
    assert result["findings"][0]["evidence"]["excerpt"] is None


def test_aturan_teks_pkm_dilewati_jujur_tanpa_blocks() -> None:
    rules = [_rule("STRUCTURE_SECTIONS"), _rule("ADMIN_PARTNER_LETTER")]

    result = check_format_compliance(rules, _clean_measurements())

    assert result["checked_rules"] == 0
    assert all(item["reason"] == "teks dokumen tidak tersedia" for item in result["skipped_rules"])


@pytest.mark.asyncio
async def test_draf_pkm_bersih_lolos_aturan_deterministik(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)

    compliance, numbers = await _run_tools(app, ruleset_id, "bersih")
    citation = crosscheck_citations(
        "draft",
        "apa",
        lambda _document_id: _draft_path("bersih"),
    )

    assert compliance["ok"] is True
    data = compliance["data"]
    assert data["findings"] == []
    assert data["checked_rules"] >= 10
    skipped = {item["code"] for item in data["skipped_rules"]}
    assert "STRUCTURE_SECTIONS" not in skipped
    assert "ADMIN_PARTNER_LETTER" not in skipped
    assert numbers["ok"] is True
    assert numbers["data"]["findings"] == []
    assert numbers["data"]["extracted"]["budget_total"] == 45_000_000
    assert numbers["data"]["extracted"]["budget_ceiling"] == 50_000_000
    assert numbers["data"]["extracted"]["duration_months"] == 8
    assert numbers["data"]["extracted"]["member_count"] == 4
    assert citation["ok"] is True
    assert citation["data"]["unmatched_citations"] == []
    assert citation["data"]["uncited_references"] == []


@pytest.mark.asyncio
async def test_draf_pkm_anggaran_melebihi_menghasilkan_temuan_plafon(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)

    compliance, numbers = await _run_tools(app, ruleset_id, "anggaran_melebihi")

    assert compliance["ok"] is True
    assert compliance["data"]["findings"] == []
    assert numbers["ok"] is True
    assert [item["code"] for item in numbers["data"]["findings"]] == ["BUDGET_OVER_CEILING"]
    finding = numbers["data"]["findings"][0]
    assert finding["severity"] == "penggugur"
    assert finding["confidence"] == "pasti"
    assert finding["evidence"]["guide_page"] is not None


@pytest.mark.asyncio
async def test_draf_pkm_struktur_dan_mitra_menghasilkan_temuan_teks(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)

    compliance, numbers = await _run_tools(app, ruleset_id, "struktur_mitra")

    assert compliance["ok"] is True
    codes = {item["code"] for item in compliance["data"]["findings"]}
    assert codes == {"STRUCTURE_SECTIONS", "ADMIN_PARTNER_LETTER", "ADMIN_CONSENT"}
    assert all(item["confidence"] == "pasti" for item in compliance["data"]["findings"])
    assert all(item["evidence"]["guide_page"] for item in compliance["data"]["findings"])
    assert numbers["ok"] is True
    assert numbers["data"]["findings"] == []


def test_limits_from_rules_pkm_memakai_plafon_dan_batas_dari_aturan() -> None:
    rules = [_rule_from_demo(item) for item in SCHEME.rules]

    limits = limits_from_rules(rules, "pengabdian")

    assert limits.budget_ceiling == 50_000_000
    assert limits.duration_limit_months == 8
    assert limits.member_min == 3
    assert limits.member_max == 6
    assert limits.proposal_type == "pengabdian"


@pytest.mark.parametrize(("texts", "expected"), NUMBER_CASES)
def test_aturan_angka_pkm_menghasilkan_temuan_saat_dilanggar(
    texts: list[str],
    expected: str,
) -> None:
    rules = [_rule_from_demo(item) for item in SCHEME.rules]
    limits = limits_from_rules(rules, "pengabdian")
    blocks = [TextBlock(text, index, None, 0) for index, text in enumerate(texts)]

    result = check_number_blocks(blocks, limits)

    assert [item["code"] for item in result["findings"]] == [expected]
    assert result["findings"][0]["severity"] == "penggugur"
    assert result["findings"][0]["confidence"] == "pasti"
