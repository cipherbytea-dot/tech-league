"""Alat `read_document`: ekstrak teks dan struktur DOCX/PDF (kontrak §6.1).

Deterministik dan tanpa jaringan. Keluaran lengkap disimpan ke
``documents.parsed_json`` beserta ``page_count`` untuk pemrosesan internal;
teks lengkap tidak pernah dikirim ke antarmuka publik. Struktur yang tidak
bisa dipastikan (heading/tabel PDF, nomor halaman DOCX) tidak dikarang.
"""

from __future__ import annotations

import re
import time
import uuid
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pdfplumber
from docx import Document as DocxDocument
from docx.oxml.ns import qn
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document
from app.services.document_text import detect_format
from app.tools.envelope import (
    DOCUMENT_NOT_FOUND,
    INTERNAL,
    INVALID_INPUT,
    ToolError,
    failure,
    success,
)

TOOL_NAME = "read_document"
DocumentResolver = Callable[[str], Path]
_PAGES_TAG = re.compile(r"<Pages>\s*(\d+)\s*</Pages>")
_HEADING_STYLE = re.compile(r"^heading\s+(\d+)", re.IGNORECASE)


def _text_stats(texts: list[str]) -> dict[str, int]:
    """Jumlah karakter dan kata dari kumpulan teks dokumen."""
    joined = "\n".join(texts)
    return {"characters": len(joined), "words": len(joined.split())}


def _docx_page_count(path: Path) -> int | None:
    """Baca ``page_count`` dari ``docProps/app.xml``; ``None`` bila tidak ada."""
    try:
        with zipfile.ZipFile(path) as archive:
            if "docProps/app.xml" not in archive.namelist():
                return None
            data = archive.read("docProps/app.xml").decode("utf-8", "ignore")
    except (OSError, zipfile.BadZipFile, KeyError):
        return None
    match = _PAGES_TAG.search(data)
    return int(match.group(1)) if match else None


def _is_section_break(paragraph: Any) -> bool:
    """True bila paragraf menutup bagian DOCX lewat ``w:sectPr``."""
    properties = paragraph._p.find(qn("w:pPr"))
    return properties is not None and properties.find(qn("w:sectPr")) is not None


def _heading_level(style: str | None) -> int | None:
    """Level heading dari gaya paragraf; ``None`` bila bukan heading."""
    if not style:
        return None
    match = _HEADING_STYLE.match(style.strip())
    return int(match.group(1)) if match else None


def _docx_structure(path: Path) -> dict[str, Any]:
    """Bangun struktur §6.1 dari DOCX memakai ``python-docx``."""
    document = DocxDocument(str(path))
    paragraphs: list[dict[str, Any]] = []
    headings: list[dict[str, Any]] = []
    sections: list[dict[str, Any]] = []
    current: list[dict[str, Any]] = []
    all_text: list[str] = []
    for index, para in enumerate(document.paragraphs):
        raw = para.text
        text = raw.strip()
        style = para.style.name if para.style is not None else None
        paragraphs.append({"index": index, "page": None, "style": style, "text": raw})
        if text:
            all_text.append(text)
            current.append({"index": index, "page": None, "style": style, "text": text})
        level = _heading_level(style)
        if level is not None and text:
            headings.append({"level": level, "text": text, "page": None})
        if _is_section_break(para):
            sections.append({"index": len(sections), "page_start": 1, "paragraphs": current})
            current = []
    sections.append({"index": len(sections), "page_start": 1, "paragraphs": current})
    tables = [
        {"index": position, "rows": len(table.rows), "columns": len(table.columns), "page": None}
        for position, table in enumerate(document.tables)
    ]
    return {
        "format": "docx",
        "page_count": _docx_page_count(path),
        "text": _text_stats(all_text),
        "sections": sections,
        "tables": tables,
        "headings": headings,
        "warnings": [],
    }


def _pdf_structure(path: Path) -> dict[str, Any]:
    """Bangun struktur §6.1 dari PDF; satu bagian per halaman, tanpa heading."""
    paragraphs: list[dict[str, Any]] = []
    sections: list[dict[str, Any]] = []
    all_text: list[str] = []
    index = 0
    with pdfplumber.open(path) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            page_paragraphs: list[dict[str, Any]] = []
            for line in (page.extract_text() or "").splitlines():
                text = line.strip()
                if not text:
                    continue
                entry = {"index": index, "page": page.page_number, "style": None, "text": text}
                paragraphs.append(entry)
                page_paragraphs.append(entry)
                all_text.append(text)
                index += 1
            sections.append(
                {
                    "index": len(sections),
                    "page_start": page.page_number,
                    "paragraphs": page_paragraphs,
                }
            )
    return {
        "format": "pdf",
        "page_count": page_count,
        "text": _text_stats(all_text),
        "sections": sections,
        "tables": [],
        "headings": [],
        "warnings": ["Struktur PDF dibaca dari baris teks; heading dan tabel tidak diekstrak."],
    }


async def _save_parsed(
    session: AsyncSession,
    document_id: str,
    data: dict[str, Any],
) -> None:
    """Simpan ``parsed_json`` + ``page_count`` bila ``document_id`` baris nyata.

    Identitas non-UUID (mis. id semu dalam uji terisolasi) dilewati tanpa galat
    supaya alat tetap dapat diuji murni; jalur produksi selalu menyimpan.
    """
    try:
        identifier = uuid.UUID(document_id)
    except (TypeError, ValueError):
        return
    document = await session.get(Document, identifier)
    if document is None:
        return
    document.parsed_json = data
    document.page_count = data.get("page_count")
    await session.commit()


async def read_document(
    document_id: str,
    session: AsyncSession,
    resolve: DocumentResolver,
) -> dict:
    """Jalankan pembacaan dokumen dengan amplop kontrak §6.0."""
    started = time.perf_counter()
    if not isinstance(document_id, str) or not document_id:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "document_id wajib berupa teks tidak kosong."),
            started,
        )
    try:
        path = resolve(document_id)
        if not path.is_file():
            raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan.")
        document_format = detect_format(path)
        structure = _docx_structure(path) if document_format == "docx" else _pdf_structure(path)
        data: dict[str, Any] = {"document_id": document_id, **structure}
        await _save_parsed(session, document_id, data)
        return success(TOOL_NAME, data, started)
    except FileNotFoundError:
        return failure(
            TOOL_NAME,
            ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan."),
            started,
        )
    except ToolError as error:
        return failure(TOOL_NAME, error, started)
    except Exception:
        return failure(
            TOOL_NAME,
            ToolError(INTERNAL, "Pembacaan dokumen gagal karena kesalahan internal."),
            started,
        )


__all__ = ["TOOL_NAME", "read_document"]
