"""Uji deterministik alat ``read_document`` terhadap DOCX dan PDF fixture.

Seluruh uji tanpa jaringan dan tanpa model AI; struktur dibaca dari berkas
sintetis di ``fixtures/``.
"""

from __future__ import annotations

import socket
import uuid
from pathlib import Path
from typing import Any

import pytest
from conftest import FIXTURES

from app.db.models import Document, DocumentKind
from app.services.storage import resolve_storage_path
from app.tools.read_document import read_document

DOCX_DRAFT = FIXTURES / "drafts" / "proposal_fiktif_v1.docx"
PDF_CLEAN = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pembacaan dokumen tidak boleh membuka jaringan keluar.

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
        raise AssertionError("Uji read_document tidak boleh membuka jaringan.")

    def guarded_create_connection(
        address: tuple[str, int], *args: object, **kwargs: object
    ) -> socket.socket:
        if is_loopback(address):
            return original_create_connection(address, *args, **kwargs)
        raise AssertionError("Uji read_document tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)


async def test_docx_draft_returns_sections_and_text_counts() -> None:
    result = await read_document("dok-1", lambda _: DOCX_DRAFT)

    assert result["ok"] is True
    assert result["tool"] == "read_document"
    data = result["data"]
    assert data["document_id"] == "dok-1"
    assert data["format"] == "docx"
    assert data["page_count"] is None
    assert data["text"]["characters"] > 0
    assert data["text"]["words"] > 0
    assert len(data["sections"]) == 2
    first = data["sections"][0]
    assert first["index"] == 0
    assert first["paragraphs"][0]["page"] is None
    assert first["paragraphs"][0]["style"] is None
    assert data["tables"] == []
    assert isinstance(data["warnings"], list)


async def test_pdf_pages_are_present_on_every_paragraph() -> None:
    result = await read_document("dok-2", lambda _: PDF_CLEAN)

    assert result["ok"] is True
    data = result["data"]
    assert data["format"] == "pdf"
    assert data["page_count"] == 2
    sections = data["sections"]
    assert len(sections) >= 1
    pages = [item["page"] for section in sections for item in section["paragraphs"]]
    assert pages and all(isinstance(page, int) and page >= 1 for page in pages)
    assert any("DOCX" in warning for warning in data["warnings"])


async def test_missing_document_returns_document_not_found() -> None:
    result = await read_document("hilang", lambda _: FIXTURES / "tidak-ada.docx")

    assert result["ok"] is False
    assert result["data"] is None
    assert result["error"]["code"] == "DOCUMENT_NOT_FOUND"


async def test_unsupported_format_returns_unsupported_format() -> None:
    result = await read_document("catatan", lambda _: FIXTURES / "manifest.json")

    assert result["ok"] is False
    assert result["error"]["code"] == "UNSUPPORTED_FORMAT"


async def test_invalid_document_id_returns_invalid_input() -> None:
    result = await read_document("", lambda _: DOCX_DRAFT)

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"


async def test_corrupt_docx_returns_parse_failed(tmp_path: Path) -> None:
    broken = tmp_path / "rusak.docx"
    broken.write_bytes(b"bukan berkas docx")

    result = await read_document("rusak", lambda _: broken)

    assert result["ok"] is False
    assert result["error"]["code"] == "PARSE_FAILED"


async def test_read_document_persists_parsed_json_and_page_count(app: Any) -> None:
    dataset = app.state.dataset
    storage_root = app.state.settings.storage_root
    docx_case = FIXTURES / "drafts" / "format_cases" / "case01_bersih.docx"
    async with app.state.session_factory() as session:
        extra = Document(
            id=uuid.uuid4(),
            project_id=dataset.project.id,
            kind=DocumentKind.DRAFT,
            version_label="v9",
            original_filename="case01_bersih.docx",
            mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            size_bytes=docx_case.stat().st_size,
            sha256="b" * 64,
            storage_key=f"projects/{dataset.project.id}/draft/{uuid.uuid4()}.docx",
            uploaded_by=dataset.owner.id,
        )
        session.add(extra)
        await session.commit()
        target = resolve_storage_path(extra.storage_key, storage_root)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(docx_case.read_bytes())

        result = await read_document(
            str(extra.id),
            lambda _id: resolve_storage_path(extra.storage_key, storage_root),
            session=session,
        )
        assert result["ok"] is True
        await session.refresh(extra)
        assert extra.page_count == 4
        assert extra.parsed_json is not None
        assert extra.parsed_json["format"] == "docx"
        assert extra.parsed_json["document_id"] == str(extra.id)
