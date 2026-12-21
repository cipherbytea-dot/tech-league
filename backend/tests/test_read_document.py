"""Uji alat `read_document` (§6.1): struktur DOCX/PDF dan penyimpanan parsed_json.

Deterministik tanpa jaringan. Berkas uji dari fixtures sintetis; DOCX ber-heading
dibuat dalam uji supaya deteksi level tidak bergantung pada fixture yang ada.
"""

from __future__ import annotations

import hashlib
import socket
from pathlib import Path
from typing import Any

import pytest
from conftest import FIXTURES
from docx import Document as DocxDocument

from app.db.models import Document, DocumentKind
from app.tools.read_document import read_document

DRAFT_PATH = FIXTURES / "drafts" / "proposal_fiktif_v1.docx"
CLEAN_PATH = FIXTURES / "drafts" / "format_cases" / "case01_bersih.docx"
GUIDE_PATH = FIXTURES / "guides" / "panduan_proposal_pemula_2027_fiktif.pdf"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pembacaan dokumen tidak boleh membuka soket apa pun."""

    def blocked(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji read_document tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


async def _session(app: Any):
    return app.state.session_factory()


async def _add_document(
    app: Any, path: Path, *, kind: DocumentKind = DocumentKind.DRAFT
) -> Document:
    dataset = app.state.dataset
    async with app.state.session_factory() as session:
        document = Document(
            project_id=dataset.project.id,
            kind=kind,
            original_filename=path.name,
            mime_type="application/octet-stream",
            size_bytes=path.stat().st_size,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            storage_key=str(path),
            uploaded_by=dataset.owner.id,
        )
        session.add(document)
        await session.commit()
        return document


def _resolve(path: Path):
    return lambda _document_id: path


@pytest.mark.asyncio
async def test_docx_mengembalikan_struktur_lengkap(app: Any) -> None:
    async with await _session(app) as session:
        result = await read_document("dokumen-uji", session, _resolve(DRAFT_PATH))

    assert result["ok"] is True
    assert result["tool"] == "read_document"
    data = result["data"]
    assert data["document_id"] == "dokumen-uji"
    assert data["format"] == "docx"
    assert data["text"]["characters"] > 0
    assert data["text"]["words"] > 0
    assert len(data["sections"]) >= 1
    assert isinstance(data["tables"], list)
    assert isinstance(data["headings"], list)
    assert data["warnings"] == []
    # Setiap bagian membawa paragraf berindeks.
    first_paragraph = data["sections"][0]["paragraphs"][0]
    assert {"index", "page", "style", "text"} <= set(first_paragraph)


@pytest.mark.asyncio
async def test_docx_page_count_dibaca_dari_docprops(app: Any) -> None:
    async with await _session(app) as session:
        result = await read_document("dokumen-uji", session, _resolve(CLEAN_PATH))

    assert result["ok"] is True
    assert result["data"]["page_count"] == 4


@pytest.mark.asyncio
async def test_docx_mendeteksi_heading_dengan_level(app: Any, tmp_path: Path) -> None:
    document = DocxDocument()
    document.add_paragraph("Judul Proposal", style="Heading 1")
    document.add_paragraph("Pendahuluan", style="Heading 2")
    document.add_paragraph("Isu biasa tanpa gaya.")
    path = tmp_path / "berheading.docx"
    document.save(path)

    async with await _session(app) as session:
        result = await read_document("dokumen-uji", session, _resolve(path))

    assert result["ok"] is True
    headings = result["data"]["headings"]
    assert [(item["level"], item["text"]) for item in headings] == [
        (1, "Judul Proposal"),
        (2, "Pendahuluan"),
    ]


@pytest.mark.asyncio
async def test_docx_menyimpan_parsed_json_dan_page_count(app: Any) -> None:
    document = await _add_document(app, DRAFT_PATH)
    async with await _session(app) as session:
        result = await read_document(str(document.id), session, _resolve(DRAFT_PATH))

    assert result["ok"] is True
    async with await _session(app) as session:
        stored = await session.get(Document, document.id)
    assert stored is not None
    assert stored.parsed_json is not None
    assert stored.parsed_json["format"] == "docx"
    assert stored.parsed_json["text"] == result["data"]["text"]
    assert stored.page_count == result["data"]["page_count"]


@pytest.mark.asyncio
async def test_pdf_mengembalikan_struktur_dan_jumlah_halaman(app: Any) -> None:
    async with await _session(app) as session:
        result = await read_document("dokumen-uji", session, _resolve(GUIDE_PATH))

    assert result["ok"] is True
    data = result["data"]
    assert data["format"] == "pdf"
    assert data["page_count"] == 3
    assert data["text"]["characters"] > 0
    assert len(data["sections"]) == 3
    assert data["headings"] == []
    assert data["tables"] == []


@pytest.mark.asyncio
async def test_document_id_kosong_melakukan_galat_input(app: Any) -> None:
    async with await _session(app) as session:
        result = await read_document("", session, _resolve(DRAFT_PATH))
    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"


@pytest.mark.asyncio
async def test_berkas_tidak_ditemukan(app: Any) -> None:
    async with await _session(app) as session:
        result = await read_document(
            "dokumen-uji", session, _resolve(Path("/ada/serta/dokumen.docx"))
        )
    assert result["ok"] is False
    assert result["error"]["code"] == "DOCUMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_format_tidak_didukung(app: Any, tmp_path: Path) -> None:
    path = tmp_path / "catatan.txt"
    path.write_text("bukan docx atau pdf", encoding="utf-8")
    async with await _session(app) as session:
        result = await read_document("dokumen-uji", session, _resolve(path))
    assert result["ok"] is False
    assert result["error"]["code"] == "UNSUPPORTED_FORMAT"


@pytest.mark.asyncio
async def test_identitas_non_uuid_tidak_menyimpan_tapi_tetap_membaca(app: Any) -> None:
    """Id semu (bukan UUID) dibaca tanpa galat; penyimpanan dilewati dengan aman."""
    async with await _session(app) as session:
        result = await read_document("bukan-uuid", session, _resolve(DRAFT_PATH))
    assert result["ok"] is True
    assert result["data"]["format"] == "docx"
