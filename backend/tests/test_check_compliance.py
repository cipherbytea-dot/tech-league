"""Uji deterministik alat ``check_compliance`` terhadap aturan panduan fixture."""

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
    Rule,
    Ruleset,
    RulesetStatus,
    Severity,
)
from app.services.compliance import evaluate_compliance
from app.services.document_structure import read_document_file
from app.services.document_text import read_text_blocks
from app.tools.check_compliance import check_compliance
from app.tools.measure_format import measure_document

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
GUIDE_RULES = MANIFEST["guide"]["rule_table"]["rules"]
DRAFT_PATH = FIXTURES / "drafts" / "proposal_fiktif_v1.docx"
PDF_PATH = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pemeriksaan kepatuhan tidak boleh membuka jaringan keluar.

    Loopback diizinkan karena event loop Windows membuat ``socketpair``.
    """
    original_connect = socket.socket.connect
    original_create_connection = socket.create_connection
    loopback = {"127.0.0.1", "::1", "localhost"}

    def is_loopback(address: object) -> bool:
        return isinstance(address, tuple) and len(address) >= 1 and address[0] in loopback

    def guarded_connect(self: socket.socket, address: object) -> None:
        if is_loopback(address):
            return original_connect(self, address)
        raise AssertionError("Uji check_compliance tidak boleh membuka jaringan.")

    def guarded_create_connection(
        address: tuple[str, int], *args: object, **kwargs: object
    ) -> socket.socket:
        if is_loopback(address):
            return original_create_connection(address, *args, **kwargs)
        raise AssertionError("Uji check_compliance tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)


def _rule(item: dict[str, Any]) -> Rule:
    return Rule(
        id=uuid.uuid4(),
        ruleset_id=uuid.uuid4(),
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


def _evaluate(path: Path, rules: list[Rule]) -> dict[str, Any]:
    measurement = measure_document(path)
    structure = read_document_file(path)
    _format, blocks = read_text_blocks(path)
    return evaluate_compliance(
        rules,
        measurement=measurement,
        structure=structure,
        document_format=measurement["format"],
        blocks=blocks,
        style="auto",
    )


def test_docx_draft_reports_expected_compliance_findings() -> None:
    outcome = _evaluate(DRAFT_PATH, [_rule(item) for item in GUIDE_RULES])

    codes = {item["code"] for item in outcome["findings"]}
    assert {"MARGIN_KIRI_MIN", "FONT_NAME", "LINE_SPACING", "MAX_TITLE_WORDS"} <= codes
    assert "MARGIN_KANAN_MIN" not in codes
    assert "PAPER_SIZE" not in codes
    for finding in outcome["findings"]:
        assert finding["severity"] in {"penggugur", "catatan"}
        assert finding["confidence"] == "pasti"
        evidence = finding["evidence"]
        assert evidence["draft_page"] is None
        assert evidence["draft_locator"] is not None
        assert len(evidence["excerpt"]) <= 300
        assert evidence["guide_page"] is not None
        proposal = finding["proposal"]
        if proposal is not None:
            assert proposal["action"] in {
                "set_margin",
                "set_font_family",
                "set_font_size",
                "set_line_spacing",
                "normalize_citation_style",
            }


def test_model_rule_is_skipped_and_recorded() -> None:
    model_item = {
        "code": "SITASI_IEEE",
        "title": "Gunakan gaya IEEE",
        "category": "sitasi",
        "requirement": "Sitasi mengikuti gaya IEEE.",
        "check_method": "model",
        "severity": "catatan",
        "guide_page": 14,
        "params": {"kind": "line_spacing", "value": 2.0},
    }
    outcome = _evaluate(DRAFT_PATH, [_rule(model_item)])

    assert outcome["checked_rules"] == 0
    assert outcome["findings"] == []
    assert outcome["skipped_rules"] == [
        {"code": "SITASI_IEEE", "reason": "check_method=model"}
    ]


def test_pdf_measurement_marks_findings_as_perkiraan() -> None:
    rule = _rule(
        {
            "code": "MARGIN_KIRI_MIN",
            "title": "Margin kiri minimal 4 cm",
            "category": "format",
            "requirement": "Margin kiri halaman minimal 4 cm.",
            "check_method": "pasti",
            "severity": "penggugur",
            "guide_page": 12,
            "params": {"min_cm": 4.0},
        }
    )
    outcome = _evaluate(PDF_PATH, [rule])

    assert outcome["findings"]
    finding = outcome["findings"][0]
    assert finding["confidence"] == "perkiraan"
    assert isinstance(finding["evidence"]["draft_page"], int)
    assert finding["evidence"]["draft_page"] >= 1
    assert finding["evidence"]["draft_locator"] is not None


async def _add_ruleset(app: Any, items: list[dict[str, Any]]) -> str:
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
        for item in items:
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


async def test_tool_measures_internally_when_measurements_are_null(app: Any) -> None:
    ruleset_id = await _add_ruleset(app, GUIDE_RULES)
    async with app.state.session_factory() as session:
        result = await check_compliance(
            "dok-1",
            ruleset_id,
            session,
            lambda _: DRAFT_PATH,
            measurements=None,
        )

    assert result["ok"] is True
    assert result["tool"] == "check_compliance"
    data = result["data"]
    assert data["format"] == "docx"
    checked = data["checked_rules"]
    skipped = data["skipped_rules"]
    assert checked + len(skipped) == len(GUIDE_RULES)
    assert all(
        item["reason"] in {"check_method=model", "unsupported_rule"} for item in skipped
    )
    assert data["findings"]
    assert all(item["evidence"]["draft_locator"] for item in data["findings"])


async def test_tool_rejects_unknown_ruleset(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await check_compliance(
            "dok-1",
            str(uuid.uuid4()),
            session,
            lambda _: DRAFT_PATH,
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "RULESET_NOT_FOUND"
