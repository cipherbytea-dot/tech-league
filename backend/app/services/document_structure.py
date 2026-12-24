"""Pembaca struktur dokumen DOCX/PDF untuk alat ``read_document``.

Bagian ini murni terhadap berkas: tanpa jaringan, tanpa basis data, dan tanpa
model AI. Teks lengkap hanya dikembalikan ke pemanggil internal; API publik
tidak pernah mengirim ``parsed_json`` (kontrak §6.1).
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import Any

import pdfplumber
from docx import Document as DocxDocument
from docx.oxml.ns import qn
from lxml import etree

from app.services.document_text import detect_format
from app.tools.envelope import DOCUMENT_NOT_FOUND, PARSE_FAILED, ToolError
from app.tools.measure_format import _read_page_count, _split_sections

HEADING_PATTERN = re.compile(r"^(?:heading|judul)\s*(\d+)$", re.IGNORECASE)
PDF_READ_WARNING = "PDF hanya menyediakan perkiraan struktur; gunakan DOCX untuk kepastian."
DOCX_PAGE_WARNING = "Jumlah halaman DOCX tidak tersedia pada properti dokumen."
MAX_EXCERPT = 300
PDF_NUMBER_PATTERN = re.compile(r"^(?:halaman|hal\.?|page)?\s*\d+$", re.IGNORECASE)


def _break_count(element: Any) -> int:
    """Hitung penanda ``w:lastRenderedPageBreak`` dalam satu elemen XML."""
    return len(list(element.iter(qn("w:lastRenderedPageBreak"))))


def _heading_level(style_name: str | None) -> int | None:
    """Ambil tingkat heading dari nama gaya bawaan Word."""
    if not style_name:
        return None
    matched = HEADING_PATTERN.match(style_name.strip())
    if matched is None:
        return None
    return int(matched.group(1))


def _docx_body_paragraphs(document: Any) -> list[Any]:
    """Daftar elemen ``w:p`` badan dokumen sesuai urutan python-docx."""
    return list(document.element.body.findall(qn("w:p")))


def _docx_page_layout(
    elements: list[Any],
) -> tuple[list[int | None], dict[int, int | None], bool]:
    """Hitung nomor halaman paragraf/tabel bila ada page break render."""
    has_breaks = any(_break_count(element) for element in elements)
    paragraph_pages: list[int | None] = []
    table_pages: dict[int, int | None] = {}
    current = 1 if has_breaks else None
    body = elements[0].getparent() if elements else None
    if body is None:
        return paragraph_pages, table_pages, has_breaks
    paragraph_index = 0
    table_index = 0
    for child in body:
        tag = child.tag
        if tag == qn("w:p"):
            paragraph_pages.append(current if has_breaks else None)
            breaks = _break_count(child)
            if has_breaks and breaks:
                current = (current or 1) + breaks
            paragraph_index += 1
        elif tag == qn("w:tbl"):
            table_pages[table_index] = current if has_breaks else None
            table_index += 1
    return paragraph_pages, table_pages, has_breaks


def _read_docx_structure(path: Path) -> dict[str, Any]:
    """Baca teks, bagian, tabel, dan heading dari DOCX."""
    document = DocxDocument(str(path))
    body = document.element.body
    groups = _split_sections(body)
    elements = _docx_body_paragraphs(document)
    pages, table_pages, has_breaks = _docx_page_layout(elements)
    paragraphs = list(document.paragraphs)
    warnings: list[str] = []
    page_count = _read_page_count(path)
    if page_count is None:
        warnings.append(DOCX_PAGE_WARNING)

    section_of: dict[int, int] = {}
    for section_index, (members, _sect_pr) in enumerate(groups):
        for index, _element in members:
            section_of[index] = section_index

    entries: list[dict[str, Any]] = []
    headings: list[dict[str, Any]] = []
    for index, paragraph in enumerate(paragraphs):
        text = paragraph.text.strip()
        if not text:
            continue
        style_name = paragraph.style.name if paragraph.style is not None else None
        page = pages[index] if index < len(pages) else None
        entry = {"index": index, "page": page, "style": style_name, "text": text}
        entries.append(entry)
        level = _heading_level(style_name)
        if level is not None:
            headings.append({"level": level, "text": text[:MAX_EXCERPT], "page": page})

    entry_by_index = {entry["index"]: entry for entry in entries}
    sections: list[dict[str, Any]] = []
    for section_index, (members, _sect_pr) in enumerate(groups):
        section_entries = [
            entry_by_index[index] for index, _element in members if index in entry_by_index
        ]
        first_page = next((item["page"] for item in section_entries if item["page"]), None)
        sections.append(
            {
                "index": section_index,
                "page_start": first_page if has_breaks else None,
                "paragraphs": section_entries,
            }
        )

    tables = [
        {
            "index": index,
            "rows": len(table.rows),
            "columns": len(table.columns),
            "page": table_pages.get(index),
        }
        for index, table in enumerate(document.tables)
    ]
    texts = [paragraph.text for paragraph in paragraphs]
    for table in document.tables:
        for row in table.rows:
            texts.extend(cell.text for cell in row.cells)
    joined = "\n".join(texts)
    return {
        "format": "docx",
        "page_count": page_count,
        "text": {"characters": len(joined), "words": len(joined.split())},
        "sections": sections,
        "tables": tables,
        "headings": headings,
        "warnings": warnings,
    }


def _pdf_sections(pages: list[Any]) -> list[dict[str, Any]]:
    """Kelompokkan halaman PDF berurutan dengan ukuran sama menjadi bagian."""
    groups: list[list[int]] = []
    previous_size: tuple[float, float] | None = None
    for index, page in enumerate(pages):
        size = (round(float(page.width), 1), round(float(page.height), 1))
        if previous_size != size:
            groups.append([])
            previous_size = size
        groups[-1].append(index)
    return [{"pages": group} for group in groups]


def _is_pdf_page_number(text: str) -> bool:
    """Baris nomor halaman sederhana tidak dihitung sebagai paragraf isi."""
    return PDF_NUMBER_PATTERN.match(text.strip()) is not None


def _read_pdf_structure(path: Path) -> dict[str, Any]:
    """Baca baris teks per halaman PDF beserta ukuran dan tabelnya."""
    with pdfplumber.open(path) as pdf:
        pages = list(pdf.pages)
        page_count = len(pages)
        lines_by_page: list[list[str]] = []
        tables: list[dict[str, Any]] = []
        for page_number, page in enumerate(pages, start=1):
            raw_text = page.extract_text() or ""
            lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
            lines = [line for line in lines if not _is_pdf_page_number(line)]
            lines_by_page.append(lines)
            for table in page.find_tables() or []:
                rows = len(table.rows)
                columns = max((len(row.cells) for row in table.rows), default=0)
                tables.append(
                    {"index": len(tables), "rows": rows, "columns": columns, "page": page_number}
                )
        groups = _pdf_sections(pages)

    sections: list[dict[str, Any]] = []
    all_lines: list[str] = []
    for section_index, group in enumerate(groups):
        paragraphs: list[dict[str, Any]] = []
        page_start = group["pages"][0] + 1
        for page_index in group["pages"]:
            for line in lines_by_page[page_index]:
                index = len(all_lines)
                all_lines.append(line)
                paragraphs.append(
                    {"index": index, "page": page_index + 1, "style": None, "text": line}
                )
        sections.append(
            {"index": section_index, "page_start": page_start, "paragraphs": paragraphs}
        )
    joined = "\n".join(all_lines)
    return {
        "format": "pdf",
        "page_count": page_count,
        "text": {"characters": len(joined), "words": len(joined.split())},
        "sections": sections,
        "tables": tables,
        "headings": [],
        "warnings": [PDF_READ_WARNING],
    }


def read_document_file(path: Path | str) -> dict[str, Any]:
    """Baca struktur satu berkas DOCX/PDF; galat dipetakan ke kode kontrak."""
    document_path = Path(path)
    if not document_path.is_file():
        raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan.")
    document_format = detect_format(document_path)
    try:
        if document_format == "docx":
            return _read_docx_structure(document_path)
        return _read_pdf_structure(document_path)
    except ToolError:
        raise
    except (
        zipfile.BadZipFile,
        KeyError,
        ValueError,
        OSError,
        etree.XMLSyntaxError,
        AttributeError,
    ) as error:
        raise ToolError(PARSE_FAILED, "Dokumen tidak dapat dibaca.") from error
    except Exception as error:  # pustaka PDF melempar tipe berbeda saat rusak
        raise ToolError(PARSE_FAILED, "Dokumen tidak dapat dibaca.") from error
