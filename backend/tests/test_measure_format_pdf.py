"""Uji pengukuran format PDF terhadap enam draf bernilai harapan.

PDF hanya menghasilkan perkiraan, jadi margin kanan dan bawah diuji sebagai
rentang, bukan angka tunggal. Seluruh uji berjalan tanpa jaringan.
"""

from __future__ import annotations

import json
import socket
from pathlib import Path

import pytest
from conftest import FIXTURES

from app.tools.measure_format import measure_document, measure_format, measure_pdf

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
PDF_CASES = MANIFEST["pdf_cases"]


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Alat ukur tidak boleh membuka soket apa pun."""

    def blocked(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji pengukuran format tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


def assert_margins(actual: dict, expected: dict) -> None:
    tolerance = expected["margin_tolerance_cm"]
    ranged = set(expected["margin_ranges_cm"])
    for side, value in expected["margins_cm"].items():
        if side in ranged:
            continue
        if value is None:
            assert actual[side] is None
            continue
        assert abs(actual[side] - value) <= tolerance[side], (side, actual[side], value)
    for side, (low, high) in expected["margin_ranges_cm"].items():
        assert low <= actual[side] <= high, (side, actual[side], low, high)


@pytest.mark.parametrize(
    "record",
    PDF_CASES,
    ids=lambda record: Path(record["path"]).stem,
)
def test_pdf_case_matches_manifest(record: dict) -> None:
    actual = measure_pdf(FIXTURES / record["path"])
    expected = record["expected"]

    assert actual["format"] == expected["format"] == "pdf"
    assert actual["page_count"] == expected["page_count"]
    assert actual["confidence_by_aspect"] == expected["confidence_by_aspect"]
    assert actual["overall_confidence"] == "perkiraan"
    assert actual["spacing"] == expected["spacing"]
    assert actual["page_numbers"] == expected["page_numbers"]
    assert actual["warnings"] == expected["warnings"]
    assert actual["typography"]["default_font"] == expected["typography"]["default_font"]
    assert actual["typography"]["runs"] == expected["typography"]["runs"]
    assert len(actual["sections"]) == len(expected["sections"])
    for section, section_expected in zip(actual["sections"], expected["sections"], strict=True):
        assert section["index"] == section_expected["index"]
        assert section["orientation"] == section_expected["orientation"]
        assert section["page_size_cm"] == section_expected["page_size_cm"]
        assert section["typography"] == section_expected["typography"]
        assert section["header_cm"] is None
        assert section["footer_cm"] is None
        assert_margins(section["margins_cm"], section_expected)


def test_pdf_warns_to_use_docx() -> None:
    record = PDF_CASES[0]

    actual = measure_pdf(FIXTURES / record["path"])

    assert any("gunakan DOCX" in warning for warning in actual["warnings"])


def test_pdf_without_text_reports_null_margins() -> None:
    record = next(item for item in PDF_CASES if item["path"].endswith("pdf06_tanpa_teks.pdf"))

    actual = measure_pdf(FIXTURES / record["path"])

    margins = actual["sections"][0]["margins_cm"]
    assert set(margins.values()) == {None}
    assert actual["typography"]["default_font"] is None
    assert actual["spacing"][0]["line_spacing"] is None


def test_pdf_measurement_is_deterministic() -> None:
    record = PDF_CASES[2]

    first = measure_pdf(FIXTURES / record["path"])
    second = measure_pdf(FIXTURES / record["path"])

    assert first == second


def test_envelope_measures_pdf() -> None:
    record = PDF_CASES[0]

    result = measure_format("dokumen-pdf", lambda _: FIXTURES / record["path"])

    assert result["ok"] is True
    assert result["data"]["format"] == "pdf"
    assert result["data"]["document_id"] == "dokumen-pdf"
    assert result["data"]["overall_confidence"] == "perkiraan"


def test_measure_document_dispatches_by_extension() -> None:
    docx_record = MANIFEST["format_cases"][0]
    pdf_record = PDF_CASES[0]

    assert measure_document(FIXTURES / docx_record["path"])["format"] == "docx"
    assert measure_document(FIXTURES / pdf_record["path"])["format"] == "pdf"


def test_corrupt_pdf_returns_parse_failed(tmp_path: Path) -> None:
    broken = tmp_path / "rusak.pdf"
    broken.write_bytes(b"bukan berkas pdf")

    result = measure_format("rusak", lambda _: broken)

    assert result["ok"] is False
    assert result["error"]["code"] == "PARSE_FAILED"
