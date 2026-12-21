"""Uji kepatuhan format §6.4: layanan murni + pembungkus alat.

Deterministik tanpa jaringan. Uji layanan memakai aturan dan pengukuran sintesis;
uji alat memakai ruleset dari manifest dan fixture DOCX sintetis.
"""

from __future__ import annotations

import json
import socket
import uuid
from typing import Any

import pytest
from conftest import FIXTURES

from app.db.models import (
    CheckMethod,
    ExtractionStrategy,
    Rule,
    Ruleset,
    RulesetStatus,
    Severity,
)
from app.services.compliance import check_format_compliance
from app.tools.check_compliance import check_compliance

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
CLEAN_PATH = FIXTURES / "drafts" / "format_cases" / "case01_bersih.docx"
LANDSCAPE_PATH = FIXTURES / "drafts" / "format_cases" / "case05_landscape.docx"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Kepatuhan format tidak boleh membuka soket apa pun."""

    def blocked(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji check_compliance tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


def _rule(
    code: str,
    params: dict[str, Any],
    *,
    severity: str = "penggugur",
    category: str = "format",
    check_method: str = "pasti",
    guide_page: int | None = 3,
) -> Rule:
    return Rule(
        id=uuid.uuid4(),
        ruleset_id=uuid.uuid4(),
        code=code,
        title=f"Aturan {code}",
        category=category,
        requirement=f"Ketentuan {code}.",
        check_method=CheckMethod(check_method),
        severity=Severity(severity),
        guide_page=guide_page,
        params=params,
        is_active=True,
    )


def _clean_measurements() -> dict[str, Any]:
    return {
        "format": "docx",
        "page_count": 4,
        "sections": [
            {
                "index": 0,
                "page_size_cm": {"width": 21.0, "height": 29.7},
                "margins_cm": {"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 4.0},
            }
        ],
        "typography": {"default_font": "Times New Roman", "default_size_pt": 12.0},
        "spacing": [{"section_index": 0, "line_spacing": 1.5}],
    }


_FORMAT_RULES = [
    _rule("PAPER_SIZE", {"paper_size": "A4"}),
    _rule("MARGIN_KIRI_MIN", {"min_cm": 4.0}),
    _rule("MARGIN_ATAS_MIN", {"min_cm": 3.0}),
    _rule("MARGIN_KANAN_MIN", {"min_cm": 3.0}),
    _rule("MARGIN_BAWAH_MIN", {"min_cm": 3.0}),
    _rule("FONT_NAME", {"family": "Times New Roman"}),
    _rule("FONT_SIZE", {"pt": 12.0}),
    _rule("LINE_SPACING", {"value": 1.5}),
    _rule("MAX_PAGES", {"max": 20}),
]


# --- Layanan murni -----------------------------------------------------------


def test_layanan_tanpa_pelanggaran_tidak_menghasilkan_temuan() -> None:
    result = check_format_compliance(_FORMAT_RULES, _clean_measurements())
    assert result["findings"] == []
    assert result["checked_rules"] == len(_FORMAT_RULES)
    assert result["skipped_rules"] == []


def test_layanan_margin_kiri_di_bawah_menghasilkan_temuan() -> None:
    measurements = _clean_measurements()
    measurements["sections"][0]["margins_cm"]["left"] = 2.5
    result = check_format_compliance([_rule("MARGIN_KIRI_MIN", {"min_cm": 4.0})], measurements)
    assert len(result["findings"]) == 1
    finding = result["findings"][0]
    assert finding["code"] == "MARGIN_KIRI_MIN"
    assert finding["severity"] == "penggugur"
    assert finding["confidence"] == "pasti"
    assert finding["evidence"]["guide_page"] == 3
    assert finding["proposal"] == {"action": "set_margin", "params": {"side": "left", "cm": 4.0}}


def test_layanan_ukuran_halaman_landscape_dihasilkan_temuan() -> None:
    measurements = _clean_measurements()
    measurements["sections"][0]["page_size_cm"] = {"width": 29.7, "height": 21.0}
    result = check_format_compliance([_rule("PAPER_SIZE", {"paper_size": "A4"})], measurements)
    assert [item["code"] for item in result["findings"]] == ["PAPER_SIZE"]
    assert result["findings"][0]["proposal"] is None


def test_layanan_nama_huruf_beda_dihasilkan_temuan() -> None:
    measurements = _clean_measurements()
    measurements["typography"]["default_font"] = "Arial"
    result = check_format_compliance(
        [_rule("FONT_NAME", {"family": "Times New Roman"})], measurements
    )
    assert [item["code"] for item in result["findings"]] == ["FONT_NAME"]
    assert result["findings"][0]["proposal"] == {
        "action": "set_font_family",
        "params": {"family": "Times New Roman"},
    }


def test_layanan_ukuran_huruf_beda_dihasilkan_temuan() -> None:
    measurements = _clean_measurements()
    measurements["typography"]["default_size_pt"] = 11.0
    result = check_format_compliance([_rule("FONT_SIZE", {"pt": 12.0})], measurements)
    assert [item["code"] for item in result["findings"]] == ["FONT_SIZE"]
    assert result["findings"][0]["proposal"] == {"action": "set_font_size", "params": {"pt": 12.0}}


def test_layanan_spasi_baris_beda_dihasilkan_temuan() -> None:
    measurements = _clean_measurements()
    measurements["spacing"][0]["line_spacing"] = 1.0
    result = check_format_compliance([_rule("LINE_SPACING", {"value": 1.5})], measurements)
    assert [item["code"] for item in result["findings"]] == ["LINE_SPACING"]
    assert result["findings"][0]["proposal"] == {
        "action": "set_line_spacing",
        "params": {"value": 1.5},
    }


def test_layanan_halaman_melebihi_batas_dihasilkan_temuan() -> None:
    measurements = _clean_measurements()
    measurements["page_count"] = 25
    result = check_format_compliance([_rule("MAX_PAGES", {"max": 20})], measurements)
    assert [item["code"] for item in result["findings"]] == ["MAX_PAGES"]


def test_layanan_aturan_model_dilewati() -> None:
    rule = _rule("SITASI_IEEE", {}, check_method="model")
    result = check_format_compliance([rule], _clean_measurements())
    assert result["checked_rules"] == 0
    assert result["skipped_rules"] == [{"code": "SITASI_IEEE", "reason": "check_method=model"}]


def test_layanan_aturan_non_format_dilewati_dengan_alasan() -> None:
    rule = _rule("MAX_BUDGET", {"max_idr": 50000000}, category="angka")
    result = check_format_compliance([rule], _clean_measurements())
    assert result["checked_rules"] == 0
    assert result["skipped_rules"][0]["code"] == "MAX_BUDGET"
    assert "angka" in result["skipped_rules"][0]["reason"]


def test_layanan_judul_belum_didukung_dilewati() -> None:
    rule = _rule("MAX_TITLE_WORDS", {"max_words": 20}, severity="catatan")
    result = check_format_compliance([rule], _clean_measurements())
    assert result["checked_rules"] == 0
    assert result["skipped_rules"][0]["code"] == "MAX_TITLE_WORDS"


# --- Pembungkus alat ---------------------------------------------------------


async def _add_ruleset(app: Any) -> str:
    async with app.state.session_factory() as session:
        ruleset = Ruleset(
            id=uuid.uuid4(),
            scheme_code="PEMULA-2027",
            institution="Universitas Contoh",
            year=2027,
            version=1,
            name="Pustaka Aturan PEMULA-2027 2027",
            status=RulesetStatus.ACTIVE,
            extraction_strategy=ExtractionStrategy.STRUCTURED,
            warnings=[],
        )
        session.add(ruleset)
        await session.flush()
        for item in MANIFEST["guide"]["rule_table"]["rules"]:
            session.add(
                Rule(
                    id=uuid.uuid4(),
                    ruleset_id=ruleset.id,
                    code=item["code"],
                    title=item["title"],
                    category=item["category"],
                    requirement=item["requirement"],
                    check_method=CheckMethod(item["check_method"]),
                    severity=Severity(item["severity"]),
                    guide_page=item["guide_page"],
                    params=item["params"],
                    is_active=True,
                )
            )
        await session.commit()
        return str(ruleset.id)


@pytest.mark.asyncio
async def test_alat_dengan_measurements_diberikan_menghitung_temuan(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)
    measurements = _clean_measurements()
    measurements["sections"][0]["margins_cm"]["left"] = 2.0
    async with app.state.session_factory() as session:
        result = await check_compliance(
            "dokumen-uji", ruleset_id, session, lambda _i: CLEAN_PATH, measurements=measurements
        )
    assert result["ok"] is True
    data = result["data"]
    assert data["document_id"] == "dokumen-uji"
    assert data["ruleset_id"] == ruleset_id
    assert data["checked_rules"] > 0
    assert "MARGIN_KIRI_MIN" in [item["code"] for item in data["findings"]]


@pytest.mark.asyncio
async def test_alat_menghitung_measurements_sendiri_dari_fixture(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)
    async with app.state.session_factory() as session:
        result = await check_compliance("dokumen-uji", ruleset_id, session, lambda _i: CLEAN_PATH)
    assert result["ok"] is True
    assert result["data"]["checked_rules"] > 0
    # case01 bersih: tidak ada temuan format.
    assert result["data"]["findings"] == []


@pytest.mark.asyncio
async def test_alat_ruleset_tidak_ditemukan(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await check_compliance(
            "dokumen-uji", str(uuid.uuid4()), session, lambda _i: CLEAN_PATH
        )
    assert result["ok"] is False
    assert result["error"]["code"] == "RULESET_NOT_FOUND"


@pytest.mark.asyncio
async def test_alat_document_id_kosong(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await check_compliance("", "abc", session, lambda _i: CLEAN_PATH)
    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"
