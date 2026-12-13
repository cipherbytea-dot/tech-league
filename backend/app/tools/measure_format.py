"""Alat `measure_format`: mengukur margin, huruf, spasi, dan nomor halaman.

DOCX diukur langsung dari pengaturan bagian, sehingga nilainya pasti. PDF hanya
dapat diperkirakan dari kotak teks, jadi seluruh aspeknya bertanda `perkiraan`
disertai anjuran memakai DOCX. Keluaran mengikuti `docs/KONTRAK_API.md` §6.2.
Alat ini deterministik dan tidak menyentuh jaringan. Nilai yang tidak ditemukan
dilaporkan null disertai peringatan; alat tidak menebak.

``Any`` dipakai untuk elemen XML mentah lxml dan objek halaman pdfplumber karena
tipe internal keduanya tidak stabil antarversi.
"""

from __future__ import annotations

import re
import time
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from docx import Document
from docx.document import Document as DocumentType
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn
from lxml import etree

from app.tools.envelope import (
    DOCUMENT_NOT_FOUND,
    INTERNAL,
    INVALID_INPUT,
    PARSE_FAILED,
    UNSUPPORTED_FORMAT,
    ToolError,
    failure,
    success,
)

TOOL_NAME = "measure_format"
TWIPS_PER_CM = 1440 / 2.54
TWIPS_PER_PT = 20
SINGLE_LINE_TWIPS = 240
CONFIDENCE_RANK = {"pasti": 0, "perkiraan": 1, "model": 2}
PAGE_FIELD = re.compile(r"\bPAGE\b")
APP_NS = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
THEME_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
HEADER_PREFIX = "/word/header"
FOOTER_PREFIX = "/word/footer"

DocumentResolver = Callable[[str], Path]

Side = str
Section = tuple[list[tuple[int, Any]], Any]


def _child(element: Any, tag: str) -> Any:
    """Ambil anak langsung pertama, aman bila induknya None."""
    if element is None:
        return None
    return element.find(qn(tag))


def _twips_to_cm(value: str | None) -> float | None:
    """Ubah twip OOXML menjadi sentimeter, bulat dua desimal."""
    if value is None:
        return None
    try:
        return round(int(value) / TWIPS_PER_CM, 2)
    except (TypeError, ValueError):
        return None


def _twips_to_pt(value: str | None) -> float | None:
    """Ubah twip OOXML menjadi poin, bulat satu desimal."""
    if value is None:
        return None
    try:
        return round(int(value) / TWIPS_PER_PT, 1)
    except (TypeError, ValueError):
        return None


def _half_points_to_pt(value: str | None) -> float | None:
    """Ubah ukuran huruf setengah poin menjadi poin."""
    if value is None:
        return None
    try:
        return round(int(value) / 2, 1)
    except (TypeError, ValueError):
        return None


def _paragraph_text(paragraph: Any) -> str:
    """Gabungkan seluruh teks ``w:t`` di dalam satu paragraf."""
    return "".join(node.text or "" for node in paragraph.iter(qn("w:t")))


def _split_sections(body: Any) -> list[Section]:
    """Pecah ``w:body`` menjadi bagian sesuai posisi ``w:sectPr``.

    Paragraf pembawa ``w:sectPr`` menutup bagian sebelumnya. ``w:sectPr``
    terakhir di ``w:body`` menutup bagian terakhir.
    """
    sections: list[Section] = []
    current: list[tuple[int, Any]] = []
    for index, paragraph in enumerate(body.findall(qn("w:p"))):
        current.append((index, paragraph))
        properties = _child(paragraph, "w:pPr")
        sect_pr = _child(properties, "w:sectPr")
        if sect_pr is not None:
            sections.append((current, sect_pr))
            current = []
    final = _child(body, "w:sectPr")
    if current:
        if final is None:
            raise ToolError(PARSE_FAILED, "Dokumen DOCX tidak memiliki pengaturan bagian akhir.")
        sections.append((current, final))
    elif not sections and final is not None:
        sections.append(([], final))
    return sections


def _styles_element(document: DocumentType) -> Any:
    """Ambil elemen ``w:styles``; dokumen tanpa styles tetap dapat diukur."""
    try:
        return document.styles.element
    except (AttributeError, KeyError, ValueError):
        return None


def _style_map(styles: Any) -> dict[str, Any]:
    """Peta ``styleId`` menjadi elemen ``w:style``."""
    if styles is None:
        return {}
    result: dict[str, Any] = {}
    for style in styles.findall(qn("w:style")):
        style_id = style.get(qn("w:styleId"))
        if style_id:
            result[style_id] = style
    return result


def _default_paragraph_style_id(styles: dict[str, Any]) -> str | None:
    """Cari style paragraf bawaan dokumen."""
    for style in styles.values():
        if style.get(qn("w:type")) != "paragraph":
            continue
        if style.get(qn("w:default")) in ("1", "true", "on"):
            return style.get(qn("w:styleId"))
    return "Normal" if "Normal" in styles else None


def _read_theme_fonts(document: DocumentType) -> dict[str, str]:
    """Baca huruf tema ``minor`` dan ``major`` dari ``theme1.xml``."""
    fonts: dict[str, str] = {}
    for part in document.part.package.iter_parts():
        if not str(part.partname).endswith("theme/theme1.xml"):
            continue
        try:
            root = etree.fromstring(part.blob)
        except etree.XMLSyntaxError:
            continue
        for scheme in ("minor", "major"):
            path = f".//{{{THEME_NS}}}fontScheme/{{{THEME_NS}}}{scheme}Font/{{{THEME_NS}}}latin"
            latin = root.find(path)
            if latin is not None and latin.get("typeface"):
                fonts[scheme] = latin.get("typeface")
    return fonts


def _read_page_count(path: Path) -> int | None:
    """Baca jumlah halaman dari ``docProps/app.xml`` bila tersedia."""
    try:
        with zipfile.ZipFile(path) as archive:
            payload = archive.read("docProps/app.xml")
    except (KeyError, OSError, zipfile.BadZipFile):
        return None
    try:
        root = etree.fromstring(payload)
    except etree.XMLSyntaxError:
        return None
    node = root.find(f"{{{APP_NS}}}Pages")
    if node is None or not node.text:
        return None
    try:
        return int(node.text)
    except ValueError:
        return None


def _paragraph_has_page_field(paragraph: Any) -> bool:
    """Deteksi field ``PAGE`` pada paragraf header atau footer."""
    for node in paragraph.iter(qn("w:fldSimple")):
        if PAGE_FIELD.search(node.get(qn("w:instr"), "")):
            return True
    for node in paragraph.iter(qn("w:instrText")):
        if PAGE_FIELD.search(node.text or ""):
            return True
    return False


def _paragraph_alignment(paragraph: Any) -> str:
    """Ambil perataan paragraf header/footer; bawaan kiri."""
    alignment = _child(_child(paragraph, "w:pPr"), "w:jc")
    value = alignment.get(qn("w:val")) if alignment is not None else None
    mapping = {
        "center": "center",
        "right": "right",
        "end": "right",
        "left": "left",
        "start": "left",
        "both": "left",
    }
    return mapping.get(value, "left")


def _number_format(value: str | None) -> str:
    """Petakan format penomoran OOXML ke nama kontrak."""
    mapping = {
        "decimal": "arabic",
        "lowerRoman": "roman_lower",
        "upperRoman": "roman_upper",
        "lowerLetter": "letter_lower",
        "upperLetter": "letter_upper",
    }
    if value is None:
        return "arabic"
    return mapping.get(value, value)


def _weighted_mode(totals: dict[Any, int], order: dict[Any, int]) -> Any:
    """Nilai dengan bobot karakter terbesar; seri dimenangkan kemunculan awal."""
    if not totals:
        return None
    return max(totals, key=lambda value: (totals[value], -order[value]))


class _DocxMeasurer:
    """Pengukur satu dokumen DOCX beserta kumpulan peringatannya."""

    def __init__(self, document: DocumentType, path: Path) -> None:
        self._document = document
        self._path = path
        self.warnings: list[str] = []
        self._seen_warnings: set[str] = set()
        self._theme_fonts = _read_theme_fonts(document)
        styles = _styles_element(document)
        self._styles = _style_map(styles)
        self._default_style_id = _default_paragraph_style_id(self._styles)
        defaults = _child(styles, "w:docDefaults")
        self._default_rpr = _child(_child(defaults, "w:rPrDefault"), "w:rPr")
        self._default_ppr = _child(_child(defaults, "w:pPrDefault"), "w:pPr")

    # Peringatan

    def _warn(self, message: str) -> None:
        self.warnings.append(message)

    def _warn_once(self, message: str) -> None:
        if message in self._seen_warnings:
            return
        self._seen_warnings.add(message)
        self._warn(message)

    # Resolusi gaya

    def _style_chain(self, style_id: str | None) -> list[Any]:
        """Rantai style dari akar ke turunan, aman terhadap siklus."""
        chain: list[Any] = []
        seen: set[str] = set()
        while style_id and style_id not in seen:
            seen.add(style_id)
            style = self._styles.get(style_id)
            if style is None:
                break
            chain.append(style)
            based_on = _child(style, "w:basedOn")
            style_id = based_on.get(qn("w:val")) if based_on is not None else None
        return list(reversed(chain))

    def _style_rprs(self, style_id: str | None) -> list[Any]:
        return [_child(style, "w:rPr") for style in self._style_chain(style_id)]

    def _style_pprs(self, style_id: str | None) -> list[Any]:
        return [_child(style, "w:pPr") for style in self._style_chain(style_id)]

    def _paragraph_style_id(self, paragraph: Any) -> str | None:
        style = _child(_child(paragraph, "w:pPr"), "w:pStyle")
        style_id = style.get(qn("w:val")) if style is not None else None
        return style_id or self._default_style_id

    def _run_style_id(self, run: Any) -> str | None:
        style = _child(_child(run, "w:rPr"), "w:rStyle")
        return style.get(qn("w:val")) if style is not None else None

    def _resolve(self, chain: list[Any], reader: Callable[[Any], Any]) -> Any:
        """Nilai dari rantai rPr; elemen belakangan menang."""
        value = None
        for rpr in chain:
            found = reader(rpr)
            if found is not None:
                value = found
        return value

    def _font_of(self, rpr: Any) -> str | None:
        fonts = _child(rpr, "w:rFonts")
        if fonts is None:
            return None
        direct = fonts.get(qn("w:ascii")) or fonts.get(qn("w:hAnsi"))
        if direct:
            return direct
        theme = fonts.get(qn("w:asciiTheme")) or fonts.get(qn("w:hAnsiTheme"))
        if not theme:
            return None
        family = "major" if theme.lower().startswith("major") else "minor"
        resolved = self._theme_fonts.get(family)
        if resolved is None:
            self._warn_once(f"font tema {theme} tidak dapat diselesaikan; nilai dilaporkan null.")
        return resolved

    def _size_of(self, rpr: Any) -> float | None:
        size = _child(rpr, "w:sz")
        if size is None:
            return None
        return _half_points_to_pt(size.get(qn("w:val")))

    def _bold_of(self, rpr: Any) -> bool | None:
        node = _child(rpr, "w:b")
        if node is None:
            return None
        value = node.get(qn("w:val"))
        if value is None:
            return True
        return value.lower() not in ("0", "false", "off")

    def _document_default(self, reader: Callable[[Any], Any]) -> Any:
        """Nilai bawaan dari docDefaults, lalu style paragraf bawaan."""
        value = reader(self._default_rpr)
        if value is not None:
            return value
        for style in self._style_chain(self._default_style_id):
            value = reader(_child(style, "w:rPr"))
            if value is not None:
                return value
        return None

    # Pengukuran

    def measure(self) -> dict:
        """Hasilkan data kontrak §6.2 untuk dokumen yang sedang diukur."""
        sections = _split_sections(self._document.element.body)
        if not sections:
            raise ToolError(PARSE_FAILED, "Dokumen DOCX tidak memiliki bagian yang dapat diukur.")

        section_payloads: list[dict] = []
        spacing_payloads: list[dict] = []
        run_payloads: list[dict] = []
        for index, (paragraphs, sect_pr) in enumerate(sections):
            runs = self._run_measurements(index, paragraphs)
            geometry = self._section_geometry(index, sect_pr)
            geometry["typography"] = self._dominant_typography(index, runs)
            section_payloads.append(geometry)
            spacing_payloads.append(self._section_spacing(index, paragraphs))
            run_payloads.extend(
                {key: value for key, value in run.items() if key != "chars"} for run in runs
            )

        default_font = self._document_default(self._font_of)
        default_size = self._document_default(self._size_of)
        if default_font is None:
            self._warn("Jenis huruf bawaan dokumen tidak ditemukan; nilai dilaporkan null.")
        if default_size is None:
            self._warn("Ukuran huruf bawaan dokumen tidak ditemukan; nilai dilaporkan null.")

        page_count = _read_page_count(self._path)
        if page_count is None:
            self._warn("page_count tidak tersedia pada properti dokumen.")

        page_numbers = self._page_numbers(sections)
        confidence = self._confidence(
            section_payloads, spacing_payloads, default_font, default_size
        )

        return {
            "format": "docx",
            "overall_confidence": confidence["overall"],
            "page_count": page_count,
            "confidence_by_aspect": confidence["by_aspect"],
            "sections": section_payloads,
            "typography": {
                "default_font": default_font,
                "default_size_pt": default_size,
                "runs": run_payloads,
            },
            "spacing": spacing_payloads,
            "page_numbers": page_numbers,
            "warnings": self.warnings,
        }

    def _run_measurements(
        self, section_index: int, paragraphs: list[tuple[int, Any]]
    ) -> list[dict]:
        runs: list[dict] = []
        for paragraph_index, paragraph in paragraphs:
            paragraph_rprs = [
                self._default_rpr,
                *self._style_rprs(self._paragraph_style_id(paragraph)),
            ]
            for run in paragraph.iter(qn("w:r")):
                text = "".join(node.text or "" for node in run.iter(qn("w:t")))
                if not text:
                    continue
                direct_rpr = _child(run, "w:rPr")
                chain = [
                    *paragraph_rprs,
                    *self._style_rprs(self._run_style_id(run)),
                    direct_rpr,
                ]
                runs.append(
                    {
                        "section_index": section_index,
                        "paragraph_index": paragraph_index,
                        "font": self._resolve(chain, self._font_of),
                        "size_pt": self._resolve(chain, self._size_of),
                        "bold": bool(self._resolve(chain, self._bold_of)),
                        "chars": len(text),
                    }
                )
        return runs

    def _dominant_typography(self, index: int, runs: list[dict]) -> dict:
        font_totals: dict[str, int] = {}
        font_order: dict[str, int] = {}
        size_totals: dict[float, int] = {}
        size_order: dict[float, int] = {}
        for run in runs:
            font = run["font"]
            if font is not None:
                font_totals[font] = font_totals.get(font, 0) + run["chars"]
                font_order.setdefault(font, len(font_order))
            size = run["size_pt"]
            if size is not None:
                size_totals[size] = size_totals.get(size, 0) + run["chars"]
                size_order.setdefault(size, len(size_order))
        font = _weighted_mode(font_totals, font_order)
        size = _weighted_mode(size_totals, size_order)
        if font is None or size is None:
            self._warn(f"Bagian {index}: tipografi tidak ditemukan; nilai dilaporkan null.")
        return {"font_name": font, "font_size_pt": size}

    def _section_geometry(self, index: int, sect_pr: Any) -> dict:
        page_size, orientation = self._page_size(index, sect_pr)
        margins, header_cm, footer_cm = self._margins(index, sect_pr)
        return {
            "index": index,
            "orientation": orientation,
            "page_size_cm": page_size,
            "margins_cm": margins,
            "header_cm": header_cm,
            "footer_cm": footer_cm,
        }

    def _page_size(self, index: int, sect_pr: Any) -> tuple[dict | None, str | None]:
        node = _child(sect_pr, "w:pgSz")
        if node is None:
            self._warn(f"Bagian {index}: ukuran halaman tidak ditemukan; nilai dilaporkan null.")
            return None, None
        width = _twips_to_cm(node.get(qn("w:w")))
        height = _twips_to_cm(node.get(qn("w:h")))
        if width is None or height is None:
            self._warn(f"Bagian {index}: ukuran halaman tidak lengkap; nilai dilaporkan null.")
            return {"width": width, "height": height}, None
        orientation = "landscape" if width > height else "portrait"
        return {"width": width, "height": height}, orientation

    def _margins(
        self, index: int, sect_pr: Any
    ) -> tuple[dict[str, float | None], float | None, float | None]:
        node = _child(sect_pr, "w:pgMar")
        if node is None:
            self._warn(
                f"Bagian {index}: pengaturan margin, header, dan footer tidak ditemukan; "
                "nilai dilaporkan null."
            )
            return {side: None for side in ("top", "right", "bottom", "left")}, None, None
        margins: dict[str, float | None] = {}
        for side in ("top", "right", "bottom", "left"):
            value = _twips_to_cm(node.get(qn(f"w:{side}")))
            if value is None:
                self._warn(f"Bagian {index}: margin {side} tidak ditemukan; nilai dilaporkan null.")
            margins[side] = value
        header_cm = _twips_to_cm(node.get(qn("w:header")))
        if header_cm is None:
            self._warn(f"Bagian {index}: jarak header tidak ditemukan; nilai dilaporkan null.")
        footer_cm = _twips_to_cm(node.get(qn("w:footer")))
        if footer_cm is None:
            self._warn(f"Bagian {index}: jarak footer tidak ditemukan; nilai dilaporkan null.")
        return margins, header_cm, footer_cm

    def _paragraph_spacing(self, paragraph: Any) -> tuple[int, str, int, int]:
        chain = [
            self._default_ppr,
            *self._style_pprs(self._paragraph_style_id(paragraph)),
            _child(paragraph, "w:pPr"),
        ]
        values: dict[str, str | None] = {
            "line": None,
            "lineRule": None,
            "before": None,
            "after": None,
        }
        for properties in chain:
            spacing = _child(properties, "w:spacing")
            if spacing is None:
                continue
            for attribute in values:
                found = spacing.get(qn(f"w:{attribute}"))
                if found is not None:
                    values[attribute] = found
        line = int(values["line"]) if values["line"] is not None else SINGLE_LINE_TWIPS
        before = int(values["before"]) if values["before"] is not None else 0
        after = int(values["after"]) if values["after"] is not None else 0
        return line, values["lineRule"] or "auto", before, after

    def _section_spacing(self, index: int, paragraphs: list[tuple[int, Any]]) -> dict:
        line_totals: dict[tuple[int, str], int] = {}
        line_order: dict[tuple[int, str], int] = {}
        before_totals: dict[int, int] = {}
        before_order: dict[int, int] = {}
        after_totals: dict[int, int] = {}
        after_order: dict[int, int] = {}
        for _, paragraph in paragraphs:
            weight = len(_paragraph_text(paragraph)) or 1
            line, rule, before, after = self._paragraph_spacing(paragraph)
            key = (line, rule)
            line_totals[key] = line_totals.get(key, 0) + weight
            line_order.setdefault(key, len(line_order))
            before_totals[before] = before_totals.get(before, 0) + weight
            before_order.setdefault(before, len(before_order))
            after_totals[after] = after_totals.get(after, 0) + weight
            after_order.setdefault(after, len(after_order))

        dominant = _weighted_mode(line_totals, line_order)
        before = _weighted_mode(before_totals, before_order)
        after = _weighted_mode(after_totals, after_order)
        if dominant is None:
            self._warn(f"Bagian {index}: spasi baris tidak ditemukan; nilai dilaporkan null.")
            return {
                "section_index": index,
                "line_spacing": None,
                "before_pt": None,
                "after_pt": None,
            }
        line, rule = dominant
        line_spacing = round(line / SINGLE_LINE_TWIPS, 2) if rule == "auto" else None
        if rule != "auto":
            self._warn(
                f"Bagian {index}: lineRule {rule} tidak dapat dinyatakan sebagai kelipatan "
                "baris; line_spacing dilaporkan null."
            )
        return {
            "section_index": index,
            "line_spacing": line_spacing,
            "before_pt": _twips_to_pt(str(before)),
            "after_pt": _twips_to_pt(str(after)),
        }

    def _page_numbers(self, sections: list[Section]) -> dict:
        number_format = None
        for _, sect_pr in sections:
            node = _child(sect_pr, "w:pgNumType")
            if node is not None and number_format is None:
                number_format = node.get(qn("w:fmt"))

        positions: set[str] = set()
        for part in self._document.part.package.iter_parts():
            name = str(part.partname)
            is_header = name.startswith(HEADER_PREFIX)
            is_footer = name.startswith(FOOTER_PREFIX)
            if not (is_header or is_footer) or b"PAGE" not in part.blob:
                continue
            try:
                root = etree.fromstring(part.blob)
            except etree.XMLSyntaxError:
                continue
            edge = "top" if is_header else "bottom"
            for paragraph in root.iter(qn("w:p")):
                if _paragraph_has_page_field(paragraph):
                    positions.add(f"{edge}_{_paragraph_alignment(paragraph)}")

        if not positions:
            return {"present": False, "position": None, "format": None}
        position = positions.pop() if len(positions) == 1 else None
        if position is None:
            self._warn(
                "Posisi nomor halaman tidak dapat dipastikan karena ada beberapa penempatan."
            )
        return {
            "present": True,
            "position": position,
            "format": _number_format(number_format),
        }

    def _confidence(
        self,
        sections: list[dict],
        spacing: list[dict],
        default_font: str | None,
        default_size: float | None,
    ) -> dict:
        margins_ok = all(
            section["page_size_cm"] is not None
            and all(value is not None for value in section["margins_cm"].values())
            for section in sections
        )
        typography_ok = (
            default_font is not None
            and default_size is not None
            and all(
                section["typography"]["font_name"] is not None
                and section["typography"]["font_size_pt"] is not None
                for section in sections
            )
        )
        spacing_ok = all(entry["line_spacing"] is not None for entry in spacing)
        by_aspect = {
            "margins": "pasti" if margins_ok else "perkiraan",
            "typography": "pasti" if typography_ok else "perkiraan",
            "spacing": "pasti" if spacing_ok else "perkiraan",
            "page_numbers": "perkiraan",
        }
        overall = max(
            (by_aspect["margins"], by_aspect["typography"], by_aspect["spacing"]),
            key=lambda value: CONFIDENCE_RANK[value],
        )
        return {"overall": overall, "by_aspect": by_aspect}


# --- Pengukuran PDF: perkiraan dari kotak teks ---------------------------------

PDF_CM_PER_PT = 2.54 / 72
PDF_ZONE_RATIO = 0.15
PDF_ESTIMATE_WARNING = (
    "Nilai PDF hanya perkiraan karena diukur dari kotak teks; gunakan DOCX untuk hasil pasti."
)
PDF_HEADER_FOOTER_WARNING = (
    "Jarak header dan footer tidak dapat diukur pada PDF; nilai dilaporkan null."
)
PDF_PARAGRAPH_WARNING = (
    "Jarak antar paragraf tidak dapat dipastikan pada PDF; nilai dilaporkan null."
)
PDF_PAGE_NUMBER_WARNING = (
    "Nomor halaman tidak terdeteksi pada lapisan teks PDF; nilai presence false."
)
PDF_FONT_NAME_WARNING = (
    "Nama huruf PDF berasal dari nama internal berkas; belum dipetakan ke nama keluarga."
)
PDF_PAGE_NUMBER_TEXT = re.compile(
    r"^(?:(?:halaman|hal\.?|hlm\.?|page)\s*)?"
    r"(?P<number>[0-9]{1,4}|[ivxlcdm]{1,7}|[IVXLCDM]{1,7})"
    r"(?:\s*(?:dari|of|/)\s*[0-9]{1,4})?$"
)
PDF_ROMAN_NUMBER = re.compile(r"^(?:[ivxlcdm]+|[IVXLCDM]+)$")
PDF_FONT_ALIASES = (
    ("timesnewroman", "Times New Roman"),
    ("times", "Times New Roman"),
    ("arial", "Arial"),
    ("helvetica", "Helvetica"),
    ("couriernew", "Courier New"),
    ("courier", "Courier New"),
    ("calibri", "Calibri"),
    ("cambria", "Cambria"),
    ("georgia", "Georgia"),
    ("verdana", "Verdana"),
    ("tahoma", "Tahoma"),
    ("garamond", "Garamond"),
    ("bookantiqua", "Book Antiqua"),
)
PDF_BOLD_MARKERS = ("bold", "black", "heavy", "semibold", "demibold")


@dataclass(frozen=True)
class _PdfLine:
    """Satu baris teks PDF beserta gaya dominannya."""

    page_index: int
    text: str
    x0: float
    x1: float
    top: float
    bottom: float
    font: str
    size: float
    bold: bool
    known_font: bool


def _pdf_font_name(raw: str | None) -> tuple[str | None, bool]:
    """Petakan nama huruf PDF ke nama keluarga; tandai bila belum dikenal."""
    if not raw:
        return None, False
    base = raw.split("+", 1)[-1]
    lowered = base.lower()
    for marker, family in PDF_FONT_ALIASES:
        if marker in lowered:
            return family, True
    cleaned = re.sub(r"[^0-9A-Za-z ]+", "", base)
    return (cleaned or None), False


def _is_bold_font(raw: str | None) -> bool:
    lowered = (raw or "").lower()
    return any(marker in lowered for marker in PDF_BOLD_MARKERS)


def _pdf_line_text(chars: list[dict]) -> str:
    return "".join(str(char.get("text", "")) for char in chars).strip()


def _pdf_dominant_style(chars: list[dict]) -> tuple[str | None, float | None, bool]:
    weights: dict[tuple[str | None, float | None], int] = {}
    order: dict[tuple[str | None, float | None], int] = {}
    bold = False
    for index, char in enumerate(chars):
        font, _ = _pdf_font_name(char.get("fontname"))
        size = char.get("size")
        size_value = None if size is None else round(float(size), 2)
        key = (font, size_value)
        weights[key] = weights.get(key, 0) + 1
        order.setdefault(key, index)
        if _is_bold_font(char.get("fontname")):
            bold = True
    if not weights:
        return None, None, False
    key = _weighted_mode(weights, order)
    return key[0], key[1], bold


def _pdf_lines(page: Any, page_index: int) -> list[_PdfLine]:
    lines: list[_PdfLine] = []
    for raw in page.extract_text_lines():
        chars = [char for char in raw.get("chars", []) if char.get("upright", True)]
        text = _pdf_line_text(chars)
        if not text:
            continue
        font, size, bold = _pdf_dominant_style(chars)
        known = font is not None and font not in {"", None}
        lines.append(
            _PdfLine(
                page_index=page_index,
                text=text,
                x0=float(raw["x0"]),
                x1=float(raw["x1"]),
                top=float(raw["top"]),
                bottom=float(raw["bottom"]),
                font=font,
                size=size,
                bold=bold,
                known_font=known,
            )
        )
    return lines


def _pdf_page_number(text: str) -> str | None:
    """Kembalikan format nomor halaman bila baris tampak seperti nomor."""
    compact = " ".join(text.split())
    match = PDF_PAGE_NUMBER_TEXT.match(compact)
    if match is None:
        return None
    number = match.group("number")
    if number.isdigit():
        return "arabic"
    if PDF_ROMAN_NUMBER.match(number):
        return "roman_upper" if number.isupper() else "roman_lower"
    return None


def _pdf_position(line: _PdfLine, page_width: float, page_height: float) -> str | None:
    center = (line.top + line.bottom) / 2
    if center <= page_height * PDF_ZONE_RATIO:
        vertical = "top"
    elif center >= page_height * (1 - PDF_ZONE_RATIO):
        vertical = "bottom"
    else:
        return None
    center_x = (line.x0 + line.x1) / 2
    if center_x <= page_width / 3:
        horizontal = "left"
    elif center_x >= page_width * 2 / 3:
        horizontal = "right"
    else:
        horizontal = "center"
    return f"{vertical}_{horizontal}"


def _pdf_page_groups(sizes: list[tuple[float, float]]) -> list[list[int]]:
    groups: list[list[int]] = []
    for index, size in enumerate(sizes):
        if groups and sizes[groups[-1][-1]] == size:
            groups[-1].append(index)
            continue
        groups.append([index])
    return groups


def _pdf_page_size(size: tuple[float, float]) -> dict:
    width_pt, height_pt = size
    return {
        "width": round(width_pt * PDF_CM_PER_PT, 2),
        "height": round(height_pt * PDF_CM_PER_PT, 2),
    }


def _pdf_margins(lines: list[_PdfLine], size: tuple[float, float]) -> dict[str, float | None]:
    body = [line for line in lines if _pdf_page_number(line.text) is None]
    if not body:
        return {side: None for side in ("top", "right", "bottom", "left")}
    width_pt, height_pt = size
    return {
        "top": round(min(line.top for line in body) * PDF_CM_PER_PT, 2),
        "right": round((width_pt - max(line.x1 for line in body)) * PDF_CM_PER_PT, 2),
        "bottom": round((height_pt - max(line.bottom for line in body)) * PDF_CM_PER_PT, 2),
        "left": round(min(line.x0 for line in body) * PDF_CM_PER_PT, 2),
    }


def _pdf_dominant_typography(lines: list[_PdfLine]) -> dict:
    weights: dict[tuple[str | None, float | None], int] = {}
    order: dict[tuple[str | None, float | None], int] = {}
    for index, line in enumerate(lines):
        key = (line.font, line.size)
        weights[key] = weights.get(key, 0) + len(line.text)
        order.setdefault(key, index)
    if not weights:
        return {"font_name": None, "font_size_pt": None}
    font, size = _weighted_mode(weights, order)
    return {"font_name": font, "font_size_pt": size}


def _pdf_line_spacing(
    lines: list[_PdfLine], size: tuple[float, float], dominant_size: float | None
) -> tuple[float | None, list[str]]:
    body = [line for line in lines if _pdf_page_number(line.text) is None]
    deltas: list[float] = []
    previous: _PdfLine | None = None
    for line in body:
        if previous is not None and previous.page_index == line.page_index:
            delta = line.top - previous.top
            if delta > 0:
                deltas.append(delta)
        previous = line
    if len(deltas) < 2 or not dominant_size:
        return None, ["spasi baris tidak dapat diukur dari baris teks"]
    median = sorted(deltas)[len(deltas) // 2]
    return round(median / dominant_size, 2), []


def _pdf_page_numbers(
    lines_by_page: list[list[_PdfLine]], sizes: list[tuple[float, float]]
) -> dict:
    positions: list[str] = []
    number_format: str | None = None
    for page_lines, size in zip(lines_by_page, sizes, strict=True):
        for line in page_lines:
            detected = _pdf_page_number(line.text)
            if detected is None:
                continue
            position = _pdf_position(line, size[0], size[1])
            if position is None:
                continue
            positions.append(position)
            if number_format is None:
                number_format = detected
    if not positions:
        return {"present": False, "position": None, "format": None}
    unique = sorted(set(positions))
    return {
        "present": True,
        "position": unique[0] if len(unique) == 1 else None,
        "format": number_format,
    }


class _PdfMeasurer:
    """Ukur satu PDF: semua nilai bertanda `perkiraan`."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.warnings: list[str] = [PDF_ESTIMATE_WARNING]

    def _warn(self, message: str) -> None:
        if message not in self.warnings:
            self.warnings.append(message)

    def measure(self) -> dict:
        import pdfplumber

        with pdfplumber.open(str(self.path)) as pdf:
            pages = list(pdf.pages)
            sizes = [(float(page.width), float(page.height)) for page in pages]
            lines_by_page = [_pdf_lines(page, index) for index, page in enumerate(pages)]
        groups = _pdf_page_groups(sizes)
        all_lines = [line for lines in lines_by_page for line in lines]
        body_lines = [line for line in all_lines if _pdf_page_number(line.text) is None]

        sections: list[dict] = []
        spacing: list[dict] = []
        runs: list[dict] = []
        for section_index, group in enumerate(groups):
            group_lines = [
                line
                for page_index in group
                for line in lines_by_page[page_index]
                if _pdf_page_number(line.text) is None
            ]
            size = sizes[group[0]]
            typography = _pdf_dominant_typography(group_lines)
            margins = _pdf_margins(group_lines, size)
            spacing_value, spacing_warnings = _pdf_line_spacing(
                group_lines, size, typography["font_size_pt"]
            )
            missing = [side for side, value in margins.items() if value is None]
            if missing:
                self._warn(
                    f"Bagian {section_index}: margin tidak ditemukan pada teks; "
                    "nilai dilaporkan null."
                )
            if spacing_value is None:
                self._warn(
                    f"Bagian {section_index}: {spacing_warnings[0]}; line_spacing dilaporkan null."
                )
            sections.append(
                {
                    "index": section_index,
                    "orientation": ("landscape" if size[0] > size[1] else "portrait"),
                    "page_size_cm": _pdf_page_size(size),
                    "margins_cm": margins,
                    "header_cm": None,
                    "footer_cm": None,
                    "typography": typography,
                }
            )
            spacing.append(
                {
                    "section_index": section_index,
                    "line_spacing": spacing_value,
                    "before_pt": None,
                    "after_pt": None,
                }
            )
            for line in group_lines:
                runs.append(
                    {
                        "section_index": section_index,
                        "paragraph_index": len(runs),
                        "font": line.font,
                        "size_pt": line.size,
                        "bold": line.bold,
                    }
                )

        page_numbers = _pdf_page_numbers(lines_by_page, sizes)
        if not page_numbers["present"]:
            self._warn(PDF_PAGE_NUMBER_WARNING)
        self._warn(PDF_HEADER_FOOTER_WARNING)
        self._warn(PDF_PARAGRAPH_WARNING)
        if any(not line.known_font for line in all_lines):
            self._warn(PDF_FONT_NAME_WARNING)

        document_typography = _pdf_dominant_typography(body_lines)
        return {
            "format": "pdf",
            "overall_confidence": "perkiraan",
            "page_count": len(pages),
            "confidence_by_aspect": {
                "margins": "perkiraan",
                "typography": "perkiraan",
                "spacing": "perkiraan",
                "page_numbers": "perkiraan",
            },
            "sections": sections,
            "typography": {
                "default_font": document_typography["font_name"],
                "default_size_pt": document_typography["font_size_pt"],
                "runs": runs,
            },
            "spacing": spacing,
            "page_numbers": page_numbers,
            "warnings": self.warnings,
        }


def _detect_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return "docx"
    if suffix == ".pdf":
        return "pdf"
    raise ToolError(
        UNSUPPORTED_FORMAT,
        "Format berkas tidak didukung; gunakan DOCX atau PDF.",
    )


def measure_docx(path: Path | str) -> dict:
    """Ukur satu berkas DOCX; galat dipetakan ke kode kontrak alat."""
    document_path = Path(path)
    if not document_path.is_file():
        raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan.")
    if _detect_format(document_path) != "docx":
        raise ToolError(
            UNSUPPORTED_FORMAT,
            "Pengukuran DOCX hanya menerima berkas dengan ekstensi .docx.",
        )
    try:
        document = Document(str(document_path))
    except (
        PackageNotFoundError,
        KeyError,
        ValueError,
        OSError,
        zipfile.BadZipFile,
        etree.XMLSyntaxError,
    ) as error:
        raise ToolError(PARSE_FAILED, "Dokumen DOCX tidak dapat dibaca.") from error
    return _DocxMeasurer(document, document_path).measure()


def measure_pdf(path: Path | str) -> dict:
    """Ukur satu berkas PDF; seluruh nilai bertanda `perkiraan`."""
    document_path = Path(path)
    if not document_path.is_file():
        raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan.")
    if _detect_format(document_path) != "pdf":
        raise ToolError(
            UNSUPPORTED_FORMAT,
            "Pengukuran PDF hanya menerima berkas dengan ekstensi .pdf.",
        )
    try:
        return _PdfMeasurer(document_path).measure()
    except ToolError:
        raise
    except Exception as error:  # pdfminer melempar berbagai tipe saat berkas rusak
        raise ToolError(PARSE_FAILED, "Dokumen PDF tidak dapat dibaca.") from error


def measure_document(path: Path | str) -> dict:
    """Arahkan pengukuran ke pembaca DOCX atau PDF menurut ekstensi berkas."""
    document_path = Path(path)
    if not document_path.is_file():
        raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan.")
    if _detect_format(document_path) == "pdf":
        return measure_pdf(document_path)
    return measure_docx(document_path)


def measure_format(document_id: str, resolve: DocumentResolver) -> dict:
    """Alat `measure_format` dengan amplop kontrak §6.0.

    ``resolve`` memetakan ``document_id`` ke berkas. Penyimpanan dokumen
    disuntik supaya alat tetap murni dan dapat diuji tanpa basis data.
    """
    started = time.perf_counter()
    if not isinstance(document_id, str) or not document_id:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "document_id wajib berupa teks tidak kosong."),
            started,
        )
    try:
        data = {"document_id": document_id}
        data.update(measure_document(resolve(document_id)))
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
            ToolError(INTERNAL, "Pengukuran gagal karena kesalahan internal."),
            started,
        )
