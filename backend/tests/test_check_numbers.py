"""Uji konsistensi angka 2.5 terhadap lima draf dan lima batas aturan.

Seluruh uji berjalan tanpa jaringan. Nilai harapan dibaca dari manifest; batas
angka dibaca dari aturan ruleset yang disimpan di basis data uji.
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
    Rule,
    Ruleset,
    RulesetStatus,
    Severity,
)
from app.services.document_text import TextBlock
from app.services.numbers import NumberLimits, check_number_blocks
from app.tools.check_numbers import check_numbers

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
NUMBER_CASES = MANIFEST["number_cases"]
PDF_SMOKE = MANIFEST["number_pdf_smoke"]
GUIDE_PAGE = MANIFEST["guide"]["rule_table"]["page"]


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pemeriksaan angka tidak boleh membuka jaringan luar.

    Soket loopback diizinkan karena event loop Windows membuat ``socketpair``
    lewat ``127.0.0.1`` saat fixture async disiapkan.
    """
    original_connect = socket.socket.connect
    original_create_connection = socket.create_connection
    loopback = {"127.0.0.1", "::1", "localhost"}

    def is_loopback(address: object) -> bool:
        return isinstance(address, tuple) and len(address) >= 1 and address[0] in loopback

    def guarded_connect(self: socket.socket, address: object) -> None:
        if is_loopback(address):
            return original_connect(self, address)
        raise AssertionError("Uji pemeriksaan angka tidak boleh membuka jaringan.")

    def guarded_create_connection(
        address: tuple[str, int], *args: object, **kwargs: object
    ) -> socket.socket:
        if is_loopback(address):
            return original_create_connection(address, *args, **kwargs)
        raise AssertionError("Uji pemeriksaan angka tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)


async def _add_ruleset(app: Any) -> str:
    """Simpan aturan panduan ke ruleset aktif untuk uji pembungkus alat."""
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


def _limits() -> NumberLimits:
    return NumberLimits(
        budget_ceiling=MANIFEST["rules"]["max_budget_idr"],
        duration_limit_months=MANIFEST["rules"]["duration_months"],
        member_min=None,
        member_max=MANIFEST["rules"]["max_team_members"],
        rules={},
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "record",
    NUMBER_CASES,
    ids=lambda record: record["name"],
)
async def test_number_case_matches_manifest(app: Any, record: dict) -> None:
    ruleset_id = await _add_ruleset(app)
    path = FIXTURES / record["path"]

    async with app.state.session_factory() as session:
        result = await check_numbers("dokumen-1", ruleset_id, session, lambda _: path)

    assert result["ok"] is True
    data = result["data"]
    assert data["extracted"] == record["expected_extracted"]
    assert [item["code"] for item in data["mismatches"]] == record["mismatch_codes"]
    assert [item["code"] for item in data["findings"]] == record["finding_codes"]
    assert {item["code"]: item["severity"] for item in data["findings"]} == record["severities"]
    assert all(item["confidence"] == "pasti" for item in data["findings"])
    assert all(item["evidence"]["draft_locator"] for item in data["findings"])


@pytest.mark.asyncio
async def test_fixture_corpus_has_five_number_drafts() -> None:
    assert len(NUMBER_CASES) == 5


@pytest.mark.asyncio
async def test_budget_and_member_findings_carry_guide_page(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)
    record = NUMBER_CASES[1]

    async with app.state.session_factory() as session:
        result = await check_numbers(
            "dokumen-1",
            ruleset_id,
            session,
            lambda _: FIXTURES / record["path"],
        )

    finding = result["data"]["findings"][0]
    assert finding["evidence"]["guide_page"] == GUIDE_PAGE


@pytest.mark.asyncio
async def test_pdf_smoke_reads_number_lines(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)

    async with app.state.session_factory() as session:
        result = await check_numbers(
            "dokumen-1",
            ruleset_id,
            session,
            lambda _: FIXTURES / PDF_SMOKE["path"],
        )

    assert result["ok"] is True
    data = result["data"]
    assert data["format"] == "pdf"
    assert data["extracted"] == PDF_SMOKE["expected_extracted"]
    assert data["mismatches"] == []
    assert data["findings"] == []


def test_title_comparison_normalizes_case_and_punctuation() -> None:
    blocks = [
        TextBlock("Judul: Analisis Pangan, Pesisir", 0, None, 0),
        TextBlock("Judul Penelitian: analisis pangan pesisir", 1, None, 0),
    ]

    result = check_number_blocks(blocks, _limits())

    assert result["extracted"]["titles"]["cover"] == "Analisis Pangan, Pesisir"
    assert result["mismatches"] == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Total anggaran yang diajukan Rp 50.000.000,00.", 50_000_000),
        ("Total anggaran yang diajukan Rp50 juta.", 50_000_000),
        ("Total anggaran yang diajukan Rp1,5 juta.", 1_500_000),
    ],
)
def test_rupiah_formats_are_parsed(text: str, expected: int) -> None:
    result = check_number_blocks([TextBlock(text, 0, None, 0)], _limits())

    assert result["extracted"]["budget_total"] == expected


def test_budget_summary_line_with_multiple_amounts_is_not_itemized() -> None:
    blocks = [
        TextBlock("Rincian anggaran bahan habis pakai: Rp24.500.000", 0, None, 0),
        TextBlock("Rincian anggaran perjalanan dinas: Rp18.000.000", 1, None, 0),
        TextBlock(
            "Rincian: bahan habis pakai Rp24.500.000; perjalanan dinas Rp18.000.000; "
            "lain-lain Rp18.500.000",
            2,
            None,
            0,
        ),
        TextBlock("Total anggaran yang diajukan adalah Rp62.500.000.", 3, None, 0),
    ]

    result = check_number_blocks(blocks, _limits())

    assert result["extracted"]["budget_total"] == 62_500_000
    assert result["extracted"]["budget_itemized_total"] == 42_500_000
    assert [item["code"] for item in result["findings"]] == [
        "BUDGET_OVER_CEILING",
        "BUDGET_ITEM_MISMATCH",
    ]


def test_member_below_minimum_is_a_finding() -> None:
    limits = NumberLimits(
        budget_ceiling=None,
        duration_limit_months=None,
        member_min=2,
        member_max=4,
        rules={},
    )

    result = check_number_blocks(
        [TextBlock("Tim terdiri atas 1 orang.", 0, None, 0)],
        limits,
    )

    assert [item["code"] for item in result["findings"]] == ["MEMBER_COUNT_OUT_OF_RANGE"]


def test_missing_values_are_null_without_findings() -> None:
    result = check_number_blocks([], _limits())

    assert result["extracted"] == {
        "budget_total": None,
        "budget_itemized_total": None,
        "budget_ceiling": MANIFEST["rules"]["max_budget_idr"],
        "duration_months": None,
        "duration_limit_months": MANIFEST["rules"]["duration_months"],
        "member_count": None,
        "member_min": None,
        "member_max": MANIFEST["rules"]["max_team_members"],
        "titles": {"cover": None, "abstract": None, "attachment": None},
    }
    assert result["mismatches"] == []
    assert result["findings"] == []


def test_checks_are_deterministic() -> None:
    blocks = [
        TextBlock("Total anggaran yang diajukan Rp55.000.000.", 0, None, 0),
        TextBlock("Bahan habis pakai: Rp55.000.000", 1, None, 0),
        TextBlock("Tim terdiri atas 4 orang.", 2, None, 0),
    ]

    assert check_number_blocks(blocks, _limits()) == check_number_blocks(blocks, _limits())


@pytest.mark.asyncio
async def test_empty_document_id_is_invalid_without_resolving(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)
    calls: list[str] = []

    async with app.state.session_factory() as session:
        result = await check_numbers("", ruleset_id, session, calls.append)

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"
    assert calls == []


@pytest.mark.asyncio
async def test_invalid_ruleset_id_is_rejected(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await check_numbers(
            "dokumen-1",
            "bukan-uuid",
            session,
            lambda _: FIXTURES,
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"


@pytest.mark.asyncio
async def test_unknown_ruleset_returns_ruleset_not_found(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await check_numbers(
            "dokumen-1",
            str(uuid.uuid4()),
            session,
            lambda _: FIXTURES,
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "RULESET_NOT_FOUND"


@pytest.mark.asyncio
async def test_missing_document_returns_document_not_found(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)

    async with app.state.session_factory() as session:
        result = await check_numbers(
            "dokumen-hilang",
            ruleset_id,
            session,
            lambda _: FIXTURES / "drafts" / "tidak-ada.docx",
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "DOCUMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_unexpected_resolver_failure_returns_internal(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)

    def resolve(_: str) -> Path:
        raise RuntimeError("penyimpanan tidak siap")

    async with app.state.session_factory() as session:
        result = await check_numbers("dokumen-1", ruleset_id, session, resolve)

    assert result["ok"] is False
    assert result["error"]["code"] == "INTERNAL"
    assert result["error"]["message"] == "Pemeriksaan angka gagal karena kesalahan internal."
