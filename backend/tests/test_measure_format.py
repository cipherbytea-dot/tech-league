"""Uji pengukuran format DOCX terhadap sepuluh draf bernilai harapan.

Seluruh uji berjalan tanpa jaringan. Nilai harapan dibaca dari
``fixtures/manifest.json`` yang dibangkitkan ``scripts/generate_fixtures.py``.
"""

from __future__ import annotations

import json
import socket
from pathlib import Path

import pytest
from conftest import FIXTURES

from app.tools.measure_format import measure_docx, measure_format

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
FORMAT_CASES = MANIFEST["format_cases"]


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Alat ukur tidak boleh membuka soket apa pun."""

    def blocked(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji pengukuran format tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


@pytest.mark.parametrize(
    "record",
    FORMAT_CASES,
    ids=lambda record: Path(record["path"]).stem,
)
def test_format_case_matches_manifest(record: dict) -> None:
    actual = measure_docx(FIXTURES / record["path"])

    assert actual == record["expected"]


def test_existing_draft_matches_manifest() -> None:
    record = MANIFEST["draft"]

    actual = measure_docx(FIXTURES / record["path"])

    assert [section["index"] for section in actual["sections"]] == [0, 1]
    for section, expected in zip(actual["sections"], record["sections"], strict=True):
        assert section["margins_cm"] == expected["margins_cm"]
        assert section["typography"]["font_name"] == expected["font_name"]
        assert section["typography"]["font_size_pt"] == expected["font_size_pt"]
    assert [entry["line_spacing"] for entry in actual["spacing"]] == [
        expected["line_spacing"] for expected in record["sections"]
    ]
    assert actual["page_count"] is None
    assert actual["warnings"] == ["page_count tidak tersedia pada properti dokumen."]


def test_measurement_is_deterministic() -> None:
    record = FORMAT_CASES[3]

    first = measure_docx(FIXTURES / record["path"])
    second = measure_docx(FIXTURES / record["path"])

    assert first == second


def test_tool_envelope_success() -> None:
    record = FORMAT_CASES[0]

    result = measure_format("dokumen-1", lambda _: FIXTURES / record["path"])

    assert result["ok"] is True
    assert result["tool"] == "measure_format"
    assert result["data"]["document_id"] == "dokumen-1"
    assert result["data"]["format"] == "docx"
    assert result["error"] is None
    assert isinstance(result["meta"]["duration_ms"], int)
    assert result["meta"]["duration_ms"] >= 0
    assert result["meta"]["cached"] is False


def test_missing_document_returns_document_not_found() -> None:
    result = measure_format(
        "dokumen-hilang",
        lambda _: FIXTURES / "drafts" / "tidak-ada.docx",
    )

    assert result["ok"] is False
    assert result["data"] is None
    assert result["error"]["code"] == "DOCUMENT_NOT_FOUND"
    assert result["error"]["retryable"] is False


def test_pdf_is_unsupported_until_subphase_2_2() -> None:
    guide = MANIFEST["guide"]["path"]

    result = measure_format("panduan", lambda _: FIXTURES / guide)

    assert result["ok"] is False
    assert result["error"]["code"] == "UNSUPPORTED_FORMAT"


def test_unknown_extension_is_unsupported() -> None:
    result = measure_format("catatan", lambda _: FIXTURES / "README.md")

    assert result["ok"] is False
    assert result["error"]["code"] == "UNSUPPORTED_FORMAT"


def test_corrupt_docx_returns_parse_failed(tmp_path: Path) -> None:
    broken = tmp_path / "rusak.docx"
    broken.write_bytes(b"bukan berkas docx")

    result = measure_format("rusak", lambda _: broken)

    assert result["ok"] is False
    assert result["error"]["code"] == "PARSE_FAILED"


def test_empty_document_id_is_invalid_without_resolving() -> None:
    calls: list[str] = []

    result = measure_format("", calls.append)

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"
    assert calls == []


def test_unexpected_resolver_failure_returns_internal() -> None:
    def resolve(_: str) -> Path:
        raise RuntimeError("penyimpanan tidak siap")

    result = measure_format("dokumen-1", resolve)

    assert result["ok"] is False
    assert result["error"]["code"] == "INTERNAL"
    assert result["error"]["message"] == "Pengukuran gagal karena kesalahan internal."
