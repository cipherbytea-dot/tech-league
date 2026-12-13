"""Pembaca teks blok untuk pemeriksaan deterministik 2.4 dan 2.5.

Blok DOCX adalah paragraf badan; blok PDF adalah baris teks. Indeks paragraf
selalu 0-based sepanjang dokumen supaya bukti temuan dapat ditunjuk kembali.
Pembaca ini tidak menebak struktur yang tidak ada: DOCX memakai paragraf asli,
PDF memakai baris yang benar-benar diekstrak.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from docx import Document as DocxDocument
from docx.oxml.ns import qn

from app.tools.envelope import (
    DOCUMENT_NOT_FOUND,
    PARSE_FAILED,
    UNSUPPORTED_FORMAT,
    ToolError,
)


@dataclass(frozen=True)
class TextBlock:
    """Satu paragraf DOCX atau satu baris PDF."""

    text: str
    paragraph_index: int
    page: int | None
    section_index: int


def detect_format(path: Path) -> str:
    """Tentukan format dari ekstensi; selain DOCX/PDF tidak didukung."""
    suffix = path.suffix.casefold()
    if suffix == ".docx":
        return "docx"
    if suffix == ".pdf":
        return "pdf"
    raise ToolError(
        UNSUPPORTED_FORMAT,
        "Pemeriksaan hanya menerima berkas .docx atau .pdf.",
    )


def _has_section_break(paragraph: object) -> bool:
    """True bila paragraf menutup bagian DOCX lewat ``w:sectPr``."""
    properties = paragraph.find(qn("w:pPr"))  # type: ignore[attr-defined]
    if properties is None:
        return False
    return properties.find(qn("w:sectPr")) is not None


def _read_docx_blocks(path: Path) -> list[TextBlock]:
    document = DocxDocument(str(path))
    blocks: list[TextBlock] = []
    section_index = 0
    for index, paragraph in enumerate(document.paragraphs):
        text = paragraph.text.strip()
        if text:
            blocks.append(
                TextBlock(
                    text=text,
                    paragraph_index=index,
                    page=None,
                    section_index=section_index,
                )
            )
        if _has_section_break(paragraph._p):
            section_index += 1
    return blocks


def _read_pdf_blocks(path: Path) -> list[TextBlock]:
    blocks: list[TextBlock] = []
    index = 0
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            for line in page_text.splitlines():
                text = line.strip()
                if not text:
                    continue
                blocks.append(
                    TextBlock(
                        text=text,
                        paragraph_index=index,
                        page=page.page_number,
                        section_index=0,
                    )
                )
                index += 1
    return blocks


def read_text_blocks(path: Path | str) -> tuple[str, list[TextBlock]]:
    """Baca blok teks DOCX/PDF; galat dipetakan ke kode alat kontrak."""
    document_path = Path(path)
    if not document_path.is_file():
        raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan.")
    document_format = detect_format(document_path)
    try:
        if document_format == "docx":
            return document_format, _read_docx_blocks(document_path)
        return document_format, _read_pdf_blocks(document_path)
    except ToolError:
        raise
    except Exception as error:  # pustaka DOCX/PDF melempar tipe berbeda saat rusak
        raise ToolError(PARSE_FAILED, "Dokumen tidak dapat dibaca.") from error
