"""Uji lintas-cek sitasi 2.4 terhadap 20 entri pustaka sintetis.

Seluruh uji berjalan tanpa jaringan. Nilai harapan dibaca dari
``fixtures/manifest.json`` yang dibangkitkan ``scripts/generate_fixtures.py``.
"""

from __future__ import annotations

import json
import socket
from pathlib import Path

import pytest
from conftest import FIXTURES
from docx import Document as DocxDocument

from app.services.citations import _pick_style
from app.tools.crosscheck_citations import crosscheck_citations

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
CITATION_CASES = MANIFEST["citation_cases"]
PDF_SMOKE = MANIFEST["citation_pdf_smoke"]


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pemeriksaan sitasi tidak boleh membuka soket apa pun."""

    def blocked(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji pemeriksaan sitasi tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


def _run(record: dict, path: Path | None = None) -> dict:
    document = path or FIXTURES / record["path"]
    return crosscheck_citations("dokumen-1", record.get("style", "apa"), lambda _: document)


@pytest.mark.parametrize(
    "record",
    CITATION_CASES,
    ids=lambda record: record["name"],
)
def test_citation_case_matches_manifest(record: dict) -> None:
    result = _run(record)

    assert result["ok"] is True
    data = result["data"]
    assert data["style"] == record["expected_style"]
    assert [
        {"raw": item["raw"], "normalized": item["normalized"]} for item in data["citations"]
    ] == record["citations"]
    assert [item["raw"] for item in data["bibliography"]] == record["bibliography"]
    assert [
        [item["citation_index"], item["reference_index"]] for item in data["matched"]
    ] == record["matched"]
    assert [item["raw"] for item in data["unmatched_citations"]] == record["unmatched"]
    assert [item["raw"] for item in data["uncited_references"]] == record["uncited"]


def test_fixture_corpus_has_twenty_bibliography_entries() -> None:
    assert sum(len(record["bibliography"]) for record in CITATION_CASES) == 20


def test_every_citation_and_reference_is_classified() -> None:
    for record in CITATION_CASES:
        data = _run(record)["data"]
        classified_citations = len(data["matched"]) + len(data["unmatched_citations"])
        assert classified_citations == len(data["citations"])


def test_apa_scores_meet_threshold_and_indices_are_stable() -> None:
    record = CITATION_CASES[0]

    data = _run(record)["data"]

    assert all(isinstance(item["score"], int) and item["score"] >= 90 for item in data["matched"])
    assert [item["paragraph_index"] for item in data["citations"]] == sorted(
        item["paragraph_index"] for item in data["citations"]
    )
    assert all(item["page"] is None for item in data["citations"])


def test_ieee_matches_by_label_with_full_score() -> None:
    record = CITATION_CASES[2]

    data = _run(record)["data"]

    assert all(item["score"] == 100 for item in data["matched"])


def test_measurement_is_deterministic() -> None:
    record = CITATION_CASES[1]

    first = _run(record)
    second = _run(record)

    assert first["data"] == second["data"]
    assert first["tool"] == second["tool"]


def test_tool_envelope_and_format() -> None:
    result = _run(CITATION_CASES[0])

    assert result["tool"] == "crosscheck_citations"
    assert result["data"]["document_id"] == "dokumen-1"
    assert result["data"]["format"] == "docx"
    assert result["error"] is None
    assert result["meta"]["cached"] is False


def test_pdf_smoke_reads_pages_and_lines() -> None:
    result = _run({**PDF_SMOKE, "style": "apa"})

    assert result["ok"] is True
    data = result["data"]
    assert data["format"] == "pdf"
    assert data["style"] == PDF_SMOKE["expected_style"]
    assert len(data["citations"]) == PDF_SMOKE["citations"]
    assert len(data["bibliography"]) == PDF_SMOKE["bibliography"]
    assert len(data["matched"]) == PDF_SMOKE["matched"]
    assert [item["raw"] for item in data["unmatched_citations"]] == PDF_SMOKE["unmatched"]
    assert [item["raw"] for item in data["uncited_references"]] == PDF_SMOKE["uncited"]
    assert all(item["page"] == 1 for item in data["citations"])


def test_document_without_bibliography_heading_keeps_all_citations_unmatched(
    tmp_path: Path,
) -> None:
    path = tmp_path / "tanpa_pustaka.docx"
    document = DocxDocument()
    document.add_paragraph("Kajian ini memakai data lapangan (Santoso, 2021).")
    document.save(path)

    data = crosscheck_citations("dokumen-1", "apa", lambda _: path)["data"]

    assert len(data["citations"]) == 1
    assert data["bibliography"] == []
    assert len(data["unmatched_citations"]) == 1


def test_same_author_with_different_year_is_not_matched(tmp_path: Path) -> None:
    path = tmp_path / "tahun_beda.docx"
    document = DocxDocument()
    document.add_paragraph("Kajian lama (Santoso, 2019).")
    document.add_paragraph("Daftar Pustaka")
    document.add_paragraph(
        "Santoso, B. (2021). Perencanaan Biaya Program Pangan. "
        "Jurnal Fiktif Kebijakan, 8(1), 33-49."
    )
    document.save(path)

    data = crosscheck_citations("dokumen-1", "apa", lambda _: path)["data"]

    assert data["matched"] == []
    assert [item["raw"] for item in data["unmatched_citations"]] == ["(Santoso, 2019)"]
    assert len(data["uncited_references"]) == 1


def test_numbered_bibliography_heading_is_recognized(tmp_path: Path) -> None:
    path = tmp_path / "pustaka_bernomor.docx"
    document = DocxDocument()
    document.add_paragraph("Kajian ini memakai data lapangan (Santoso, 2021).")
    document.add_paragraph("6. Daftar Pustaka")
    document.add_paragraph(
        "Santoso, B. (2021). Perencanaan Biaya Program Pangan. "
        "Jurnal Fiktif Kebijakan, 8(1), 33-49."
    )
    document.save(path)

    data = crosscheck_citations("dokumen-1", "apa", lambda _: path)["data"]

    assert len(data["bibliography"]) == 1
    assert data["unmatched_citations"] == []
    assert data["uncited_references"] == []


@pytest.mark.parametrize("style", ["", "mla", "APA"])
def test_invalid_style_is_rejected(style: str) -> None:
    result = crosscheck_citations("dokumen-1", style, lambda _: FIXTURES)

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"


def test_empty_document_id_is_invalid_without_resolving() -> None:
    calls: list[str] = []

    result = crosscheck_citations("", "apa", calls.append)

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"
    assert calls == []


def test_missing_document_returns_document_not_found() -> None:
    result = crosscheck_citations(
        "dokumen-hilang",
        "apa",
        lambda _: FIXTURES / "drafts" / "tidak-ada.docx",
    )

    assert result["ok"] is False
    assert result["error"]["code"] == "DOCUMENT_NOT_FOUND"
    assert result["error"]["retryable"] is False


def test_unknown_extension_is_unsupported() -> None:
    result = crosscheck_citations("catatan", "apa", lambda _: FIXTURES / "README.md")

    assert result["ok"] is False
    assert result["error"]["code"] == "UNSUPPORTED_FORMAT"


def test_corrupt_docx_returns_parse_failed(tmp_path: Path) -> None:
    broken = tmp_path / "rusak.docx"
    broken.write_bytes(b"bukan berkas docx")

    result = crosscheck_citations("rusak", "apa", lambda _: broken)

    assert result["ok"] is False
    assert result["error"]["code"] == "PARSE_FAILED"


def test_unexpected_resolver_failure_returns_internal() -> None:
    def resolve(_: str) -> Path:
        raise RuntimeError("penyimpanan tidak siap")

    result = crosscheck_citations("dokumen-1", "apa", resolve)

    assert result["ok"] is False
    assert result["error"]["code"] == "INTERNAL"
    assert result["error"]["message"] == "Pemeriksaan sitasi gagal karena kesalahan internal."


def test_auto_memilih_apa_saat_kutipan_apa_lebih_banyak() -> None:
    apa = [{"index": 0}, {"index": 1}]
    ieee = [{"index": 0}]

    assert _pick_style(apa, ieee) == "apa"


def test_auto_memilih_ieee_saat_kutipan_ieee_lebih_banyak() -> None:
    apa = [{"index": 0}]
    ieee = [{"index": 0}, {"index": 1}]

    assert _pick_style(apa, ieee) == "ieee"


def test_auto_seri_memilih_apa() -> None:
    assert _pick_style([{"index": 0}], [{"index": 0}]) == "apa"


def test_style_auto_mendeteksi_ieee_dari_draf() -> None:
    record = CITATION_CASES[2]

    result = _run({**record, "style": "auto"})

    assert result["ok"] is True
    assert result["data"]["style"] == "ieee"


def test_style_auto_mendeteksi_apa_dari_draf() -> None:
    record = CITATION_CASES[0]

    result = _run({**record, "style": "auto"})

    assert result["ok"] is True
    assert result["data"]["style"] == "apa"
