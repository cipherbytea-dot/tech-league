"""Pemeriksaan kepatuhan deterministik untuk alat ``check_compliance``.

Seluruh fungsi murni: menerima aturan, hasil ``measure_format``, struktur
``read_document``, dan blok teks. Tidak ada jaringan, model AI, atau tulis DB.
Bentuk temuan mengikuti ``FindingDraft`` pada kontrak §6.0 dan §6.4.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app.db.models import CheckMethod, Rule
from app.services.citations import crosscheck_blocks
from app.services.document_text import TextBlock

CONFIDENCE_DOCX = "pasti"
CONFIDENCE_PDF = "perkiraan"
EXCERPT_MAX = 300
TITLE_MAX = 200
EPSILON = 1e-6
SIZE_TOLERANCE = 0.25
SPACING_TOLERANCE = 0.05
PAGE_SIZE_TOLERANCE = 0.2
A4_CM = (21.0, 29.7)
DEFAULT_REQUIRED_SECTIONS = ("abstrak", "metode", "anggaran", "lampiran")
MARGIN_LABELS = {"left": "kiri", "right": "kanan", "top": "atas", "bottom": "bawah"}
MARGIN_CODES = {
    "MARGIN_KIRI_MIN": "left",
    "MARGIN_KANAN_MIN": "right",
    "MARGIN_ATAS_MIN": "top",
    "MARGIN_BAWAH_MIN": "bottom",
}
SUPPORTED_KINDS = frozenset(
    {
        "margin_min",
        "page_size",
        "font_family",
        "font_size",
        "line_spacing",
        "page_limit",
        "section_required",
        "page_numbering",
        "title_format",
        "min_references",
    }
)


@dataclass(frozen=True)
class ComplianceContext:
    """Data masukan murni untuk seluruh pemeriksaan aturan."""

    measurement: Mapping[str, Any]
    structure: Mapping[str, Any]
    document_format: str
    blocks: Sequence[TextBlock] | None
    style: str

    @property
    def confidence(self) -> str:
        return CONFIDENCE_DOCX if self.document_format == "docx" else CONFIDENCE_PDF


def _number(value: Any) -> float | None:
    """Angka bukan boolean; ``None`` bila bukan angka hingga."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _int_number(value: Any) -> int | None:
    """Bilangan bulat dari angka atau ``None`` bila tidak utuh."""
    number = _number(value)
    if number is None or not number.is_integer():
        return None
    return int(number)


def _fmt(value: float) -> str:
    """Angka desimal ringkas dengan koma sesuai penulisan Indonesia."""
    return f"{value:g}".replace(".", ",")


def _clean(text: str, maximum: int) -> str:
    """Potong teks agar tidak melampaui batas kontrak."""
    return text[:maximum]


def _valid_proposal(action: str, params: dict[str, Any]) -> dict[str, Any] | None:
    """Hanya izinkan aksi revisi yang tercantum pada kontrak §6.11."""
    if action == "set_margin":
        side = params.get("side")
        cm = _number(params.get("cm"))
        if side not in MARGIN_LABELS or cm is None or not 0 <= cm <= 10:
            return None
    elif action == "set_font_family":
        family = params.get("family")
        if not isinstance(family, str) or not family.strip():
            return None
    elif action == "set_font_size":
        pt = _number(params.get("pt"))
        if pt is None or not 6 <= pt <= 24:
            return None
    elif action == "set_line_spacing":
        value = _number(params.get("value"))
        if value is None or not 1.0 <= value <= 3.0:
            return None
    elif action == "normalize_citation_style":
        if params.get("style") not in {"apa", "ieee"}:
            return None
    else:
        return None
    return {"action": action, "params": params}


def _normalize_kind(rule: Rule) -> tuple[str | None, dict[str, Any]]:
    """Tentukan jenis pemeriksaan dari ``params.kind`` atau kode aturan seed."""
    params = dict(rule.params or {})
    explicit = params.get("kind")
    if isinstance(explicit, str) and explicit.strip():
        kind = explicit.strip().lower()
        return (kind if kind in SUPPORTED_KINDS else None), params
    code = str(rule.code).upper()
    if code in MARGIN_CODES:
        params.setdefault("side", MARGIN_CODES[code])
        return "margin_min", params
    if code in {"PAPER_SIZE", "PAGE_SIZE"}:
        params.setdefault("paper_size", params.get("value") or "A4")
        return "page_size", params
    if code in {"FONT_NAME", "FONT_FAMILY"}:
        return "font_family", params
    if code == "FONT_SIZE":
        return "font_size", params
    if code in {"LINE_SPACING", "SPACING"}:
        return "line_spacing", params
    if code in {"MAX_PAGES", "PAGE_LIMIT"}:
        return "page_limit", params
    if code in {"SECTION_REQUIRED", "REQUIRED_SECTION"}:
        return "section_required", params
    if code in {"PAGE_NUMBERING", "PAGE_NUMBER"}:
        return "page_numbering", params
    if code in {"TITLE_FORMAT", "MAX_TITLE_WORDS"}:
        return "title_format", params
    if code == "MIN_REFERENCES":
        return "min_references", params
    return None, params


def _all_paragraphs(structure: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Ratakan paragraf seluruh bagian sambil membawa indeks bagiannya."""
    result: list[dict[str, Any]] = []
    for section in structure.get("sections") or []:
        if not isinstance(section, Mapping):
            continue
        section_index = int(section.get("index") or 0)
        for paragraph in section.get("paragraphs") or []:
            if isinstance(paragraph, Mapping):
                result.append({**paragraph, "section": section_index})
    return result


def _paragraph_map(ctx: ComplianceContext) -> dict[int, dict[str, Any]]:
    """Peta indeks paragraf global ke data paragraf dan bagiannya."""
    mapped: dict[int, dict[str, Any]] = {}
    for paragraph in _all_paragraphs(ctx.structure):
        index = _int_number(paragraph.get("index")) or 0
        mapped[index] = paragraph
    return mapped


def _section_paragraphs(ctx: ComplianceContext, section_index: int) -> list[dict[str, Any]]:
    """Paragraf milik satu bagian menurut indeks bagian."""
    return [item for item in _all_paragraphs(ctx.structure) if item["section"] == section_index]


def _draft_page(ctx: ComplianceContext, page: Any, section_index: int) -> int | None:
    """Untuk PDF halaman wajib angka; untuk DOCX boleh ``null``."""
    number = _int_number(page)
    if ctx.document_format != "pdf":
        return None
    if number is not None and number >= 1:
        return number
    sections = ctx.structure.get("sections") or []
    if isinstance(sections, list):
        for section in sections:
            if isinstance(section, Mapping) and section.get("index") == section_index:
                start = _int_number(section.get("page_start"))
                if start is not None and start >= 1:
                    return start
    return 1


def _section_locator(
    ctx: ComplianceContext,
    section_index: int,
) -> tuple[dict[str, int], int | None]:
    """Lokator paragraf pertama pada satu bagian."""
    paragraphs = _section_paragraphs(ctx, section_index)
    if paragraphs:
        first = paragraphs[0]
        index = _int_number(first.get("index")) or 0
        return (
            {"section": section_index, "paragraph": index, "char": 0},
            _draft_page(ctx, first.get("page"), section_index),
        )
    return (
        {"section": section_index, "paragraph": 0, "char": 0},
        _draft_page(ctx, None, section_index),
    )


def _paragraph_locator(
    ctx: ComplianceContext,
    paragraph_index: int,
) -> tuple[dict[str, int], int | None]:
    """Lokator satu paragraf global; bila tidak ada, arahkan ke awal bagian 0."""
    paragraph = _paragraph_map(ctx).get(paragraph_index)
    if paragraph is None:
        return (
            {"section": 0, "paragraph": paragraph_index, "char": 0},
            _draft_page(ctx, None, 0),
        )
    section_index = int(paragraph.get("section") or 0)
    return (
        {"section": section_index, "paragraph": paragraph_index, "char": 0},
        _draft_page(ctx, paragraph.get("page"), section_index),
    )


def _last_locator(ctx: ComplianceContext) -> tuple[dict[str, int], int | None]:
    """Lokator paragraf terakhir dokumen untuk temuan tingkat dokumen."""
    paragraphs = _all_paragraphs(ctx.structure)
    if not paragraphs:
        return _section_locator(ctx, 0)
    last = paragraphs[-1]
    return _paragraph_locator(ctx, _int_number(last.get("index")) or 0)


def _finding(
    rule: Rule,
    ctx: ComplianceContext,
    *,
    title: str,
    description: str,
    locator: dict[str, int],
    draft_page: int | None,
    excerpt: str,
    proposal: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Susun satu ``FindingDraft`` lengkap dengan bukti halaman dan lokasi."""
    return {
        "code": rule.code,
        "title": _clean(title, TITLE_MAX),
        "description": description,
        "severity": rule.severity.value,
        "confidence": ctx.confidence,
        "evidence": {
            "guide_page": rule.guide_page,
            "draft_page": draft_page,
            "draft_locator": locator,
            "excerpt": _clean(excerpt, EXCERPT_MAX),
        },
        "proposal": proposal,
    }


def _rule_description(rule: Rule, fallback: str) -> str:
    """Pakai ketentuan aturan sebagai deskripsi temuan bila tersedia."""
    return rule.requirement if isinstance(rule.requirement, str) and rule.requirement else fallback


def _eval_margin(rule: Rule, params: dict[str, Any], ctx: ComplianceContext) -> dict | None:
    """Periksa margin per sisi untuk setiap bagian; laporkan bagian pertama yang kurang."""
    side = params.get("side")
    threshold = _number(params.get("min_cm", params.get("min", params.get("value"))))
    if side not in MARGIN_LABELS or threshold is None:
        return None
    sections = ctx.measurement.get("sections") or []
    for position, section in enumerate(sections):
        if not isinstance(section, Mapping):
            continue
        margins = section.get("margins_cm") or {}
        value = _number(margins.get(side)) if isinstance(margins, Mapping) else None
        if value is None or value + EPSILON >= threshold:
            continue
        section_index = _int_number(section.get("index"))
        index = section_index if section_index is not None else position
        label = MARGIN_LABELS[side]
        locator, page = _section_locator(ctx, index)
        excerpt = (
            f"Margin {label} bagian {index + 1}: {_fmt(value)} cm; "
            f"minimal {_fmt(threshold)} cm."
        )
        params_out = {"side": side, "cm": round(threshold, 2)}
        return _finding(
            rule,
            ctx,
            title=rule.title or f"Margin {label} kurang dari {_fmt(threshold)} cm",
            description=_rule_description(rule, excerpt),
            locator=locator,
            draft_page=page,
            excerpt=excerpt,
            proposal=_valid_proposal("set_margin", params_out),
        )
    return None


def _page_dimensions(params: dict[str, Any]) -> tuple[tuple[float, float], str] | None:
    """Ukuran halaman yang diharapkan dan labelnya."""
    spec = params.get("paper_size", params.get("value", params.get("size", "A4")))
    if isinstance(spec, str) and spec.strip().upper() == "A4":
        return A4_CM, "A4"
    width = _number(params.get("width_cm", params.get("width")))
    height = _number(params.get("height_cm", params.get("height")))
    if width is not None and height is not None and width > 0 and height > 0:
        return (width, height), f"{_fmt(width)} x {_fmt(height)} cm"
    return None


def _eval_page_size(rule: Rule, params: dict[str, Any], ctx: ComplianceContext) -> dict | None:
    """Ukuran halaman tiap bagian harus sama dengan ukuran yang diwajibkan."""
    expected = _page_dimensions(params)
    if expected is None:
        return None
    (want_w, want_h), label = expected
    want_sorted = sorted((want_w, want_h))
    sections = ctx.measurement.get("sections") or []
    for position, section in enumerate(sections):
        if not isinstance(section, Mapping):
            continue
        size = section.get("page_size_cm") or {}
        if not isinstance(size, Mapping):
            continue
        width = _number(size.get("width"))
        height = _number(size.get("height"))
        if width is None or height is None:
            continue
        actual = sorted((width, height))
        if all(
            abs(a - b) <= PAGE_SIZE_TOLERANCE
            for a, b in zip(actual, want_sorted, strict=False)
        ):
            continue
        section_index = _int_number(section.get("index"))
        index = section_index if section_index is not None else position
        locator, page = _section_locator(ctx, index)
        excerpt = (
            f"Ukuran halaman bagian {index + 1}: {_fmt(width)} x {_fmt(height)} cm; "
            f"wajib {label}."
        )
        return _finding(
            rule,
            ctx,
            title=rule.title or f"Ukuran halaman bukan {label}",
            description=_rule_description(rule, excerpt),
            locator=locator,
            draft_page=page,
            excerpt=excerpt,
        )
    return None


def _font_matches(font: str, allowed: set[str]) -> bool:
    """Bandingkan nama huruf tanpa peka huruf besar/kecil dan spasi ganda."""
    normalized = " ".join(font.split()).casefold()
    return normalized in allowed


def _allowed_fonts(params: dict[str, Any]) -> list[str]:
    """Daftar huruf yang diizinkan dari parameter aturan."""
    raw = params.get("allowed", params.get("families", params.get("allowed_families")))
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, (list, tuple)):
        family = params.get("family")
        raw = [family] if isinstance(family, str) and family.strip() else []
    return [str(item).strip() for item in raw if str(item).strip()]


def _first_font_violation(
    ctx: ComplianceContext,
    allowed_set: set[str],
) -> tuple[int, int, str] | None:
    """Temukan pelanggaran huruf pertama: run, huruf bawaan, lalu tiap bagian."""
    typography = ctx.measurement.get("typography") or {}
    for run in typography.get("runs") or []:
        if not isinstance(run, Mapping):
            continue
        font = run.get("font")
        if isinstance(font, str) and font.strip() and not _font_matches(font, allowed_set):
            return (
                _int_number(run.get("section_index")) or 0,
                _int_number(run.get("paragraph_index")) or 0,
                font,
            )
    default_font = typography.get("default_font")
    if isinstance(default_font, str) and default_font.strip():
        if not _font_matches(default_font, allowed_set):
            return (0, 0, default_font)
    for section in ctx.measurement.get("sections") or []:
        if not isinstance(section, Mapping):
            continue
        style_font = (section.get("typography") or {}).get("font_name")
        if isinstance(style_font, str) and style_font.strip():
            if not _font_matches(style_font, allowed_set):
                return (_int_number(section.get("index")) or 0, -1, style_font)
    return None


def _eval_font_family(rule: Rule, params: dict[str, Any], ctx: ComplianceContext) -> dict | None:
    """Periksa huruf default dan run terhadap daftar huruf yang diizinkan."""
    allowed = _allowed_fonts(params)
    if not allowed:
        return None
    allowed_set = {" ".join(item.split()).casefold() for item in allowed}
    violation = _first_font_violation(ctx, allowed_set)
    if violation is None:
        return None
    section_index, paragraph_index, font = violation
    if paragraph_index >= 0:
        locator, page = _paragraph_locator(ctx, paragraph_index)
        section_index = locator["section"]
    else:
        locator, page = _section_locator(ctx, section_index)
    expected = params.get("family") if isinstance(params.get("family"), str) else allowed[0]
    excerpt = f"Huruf pada bagian {section_index + 1}: {font}; wajib {expected}."
    return _finding(
        rule,
        ctx,
        title=rule.title or f"Huruf bukan {expected}",
        description=_rule_description(rule, excerpt),
        locator=locator,
        draft_page=page,
        excerpt=excerpt,
        proposal=_valid_proposal("set_font_family", {"family": expected}),
    )


def _size_bounds(params: dict[str, Any]) -> tuple[float | None, float | None, float | None] | None:
    """Rentang ukuran huruf yang diwajibkan beserta nilai target usulan."""
    exact = _number(params.get("pt", params.get("value")))
    low = _number(params.get("min_pt", params.get("min")))
    high = _number(params.get("max_pt", params.get("max")))
    if exact is not None and low is None and high is None:
        low = high = exact
    if low is None and high is None:
        return None
    return low, high, exact


def _eval_font_size(rule: Rule, params: dict[str, Any], ctx: ComplianceContext) -> dict | None:
    """Ukuran huruf dominan tiap bagian harus berada dalam rentang."""
    bounds = _size_bounds(params)
    if bounds is None:
        return None
    low, high, exact = bounds
    tolerance = _number(params.get("tolerance_pt")) or SIZE_TOLERANCE
    typography = ctx.measurement.get("typography") or {}
    default_size = _number(typography.get("default_size_pt"))
    for position, section in enumerate(ctx.measurement.get("sections") or []):
        if not isinstance(section, Mapping):
            continue
        section_index = _int_number(section.get("index"))
        index = section_index if section_index is not None else position
        style = section.get("typography") or {}
        value = _number(style.get("font_size_pt")) if isinstance(style, Mapping) else None
        if value is None:
            value = default_size
        if value is None:
            continue
        too_small = low is not None and value < low - tolerance
        too_large = high is not None and value > high + tolerance
        if not too_small and not too_large:
            continue
        target = exact if exact is not None else (low if too_small else high)
        return _font_size_finding(rule, ctx, index, value, low, high, exact, target)
    return None


def _font_size_finding(
    rule: Rule,
    ctx: ComplianceContext,
    section_index: int,
    value: float,
    low: float | None,
    high: float | None,
    exact: float | None,
    target: float | None,
) -> dict[str, Any]:
    """Bentuk temuan ukuran huruf dengan lokator run pertama yang melanggar."""
    paragraph_index = _first_section_run_offending(ctx, section_index, low, high)
    if paragraph_index is not None:
        locator, page = _paragraph_locator(ctx, paragraph_index)
    else:
        locator, page = _section_locator(ctx, section_index)
    if exact is not None:
        requirement = f"{_fmt(exact)} pt"
    elif low is not None and high is not None:
        requirement = f"{_fmt(low)}–{_fmt(high)} pt"
    elif low is not None:
        requirement = f"minimal {_fmt(low)} pt"
    else:
        requirement = f"maksimal {_fmt(high or 0)} pt"
    excerpt = f"Ukuran huruf bagian {section_index + 1}: {_fmt(value)} pt; wajib {requirement}."
    proposal = _valid_proposal("set_font_size", {"pt": round(target, 2)}) if target else None
    return _finding(
        rule,
        ctx,
        title=rule.title or f"Ukuran huruf bukan {requirement}",
        description=_rule_description(rule, excerpt),
        locator=locator,
        draft_page=page,
        excerpt=excerpt,
        proposal=proposal,
    )


def _first_section_run_offending(
    ctx: ComplianceContext,
    section_index: int,
    low: float | None,
    high: float | None,
) -> int | None:
    """Indeks paragraf run pertama di bagian tertentu yang ukurannya melanggar."""
    typography = ctx.measurement.get("typography") or {}
    for run in typography.get("runs") or []:
        if not isinstance(run, Mapping):
            continue
        if (_int_number(run.get("section_index")) or 0) != section_index:
            continue
        size = _number(run.get("size_pt"))
        if size is None:
            continue
        if (low is not None and size < low - SIZE_TOLERANCE) or (
            high is not None and size > high + SIZE_TOLERANCE
        ):
            return _int_number(run.get("paragraph_index")) or 0
    return None


def _spacing_bounds(
    params: dict[str, Any],
) -> tuple[float | None, float | None, float | None] | None:
    """Rentang spasi baris yang diwajibkan beserta nilai target usulan."""
    exact = _number(params.get("value", params.get("line_spacing", params.get("exact"))))
    low = _number(params.get("min_value", params.get("min")))
    high = _number(params.get("max_value", params.get("max")))
    if exact is not None and low is None and high is None:
        low = high = exact
    if low is None and high is None:
        return None
    return low, high, exact


def _eval_line_spacing(rule: Rule, params: dict[str, Any], ctx: ComplianceContext) -> dict | None:
    """Spasi baris tiap bagian harus sesuai nilai atau rentang aturan."""
    bounds = _spacing_bounds(params)
    if bounds is None:
        return None
    low, high, exact = bounds
    for entry in ctx.measurement.get("spacing") or []:
        if not isinstance(entry, Mapping):
            continue
        value = _number(entry.get("line_spacing"))
        if value is None:
            continue
        too_small = low is not None and value < low - SPACING_TOLERANCE
        too_large = high is not None and value > high + SPACING_TOLERANCE
        if not too_small and not too_large:
            continue
        section_index = _int_number(entry.get("section_index")) or 0
        target = exact if exact is not None else (low if too_small else high)
        locator, page = _section_locator(ctx, section_index)
        requirement = (
            _fmt(exact) if exact is not None else _spacing_range_label(low, high)
        )
        excerpt = (
            f"Spasi baris bagian {section_index + 1}: {_fmt(value)}; wajib {requirement}."
        )
        proposal = (
            _valid_proposal("set_line_spacing", {"value": round(target, 2)})
            if target is not None
            else None
        )
        return _finding(
            rule,
            ctx,
            title=rule.title or f"Spasi baris bukan {requirement}",
            description=_rule_description(rule, excerpt),
            locator=locator,
            draft_page=page,
            excerpt=excerpt,
            proposal=proposal,
        )
    return None


def _spacing_range_label(low: float | None, high: float | None) -> str:
    """Label rentang spasi baris untuk teks temuan."""
    if low is not None and high is not None:
        return f"{_fmt(low)}–{_fmt(high)}"
    if low is not None:
        return f"minimal {_fmt(low)}"
    return f"maksimal {_fmt(high or 0)}"


def _eval_page_limit(rule: Rule, params: dict[str, Any], ctx: ComplianceContext) -> dict | None:
    """Jumlah halaman tidak boleh melebihi batas aturan."""
    maximum = _int_number(params.get("max", params.get("max_pages", params.get("limit"))))
    page_count = _int_number(ctx.measurement.get("page_count"))
    if maximum is None or page_count is None or page_count <= maximum:
        return None
    locator, page = _last_locator(ctx)
    excerpt = f"Jumlah halaman {page_count}; maksimum {maximum}."
    return _finding(
        rule,
        ctx,
        title=rule.title or f"Jumlah halaman melebihi {maximum}",
        description=_rule_description(rule, excerpt),
        locator=locator,
        draft_page=page,
        excerpt=excerpt,
    )


def _required_sections(params: dict[str, Any]) -> list[str]:
    """Daftar nama bagian wajib dari parameter atau bawaan kontrak."""
    raw = params.get("sections", params.get("required", params.get("names")))
    if isinstance(raw, str):
        names = [raw]
    elif isinstance(raw, (list, tuple)):
        names = [str(item) for item in raw]
    else:
        names = list(DEFAULT_REQUIRED_SECTIONS)
    return [name.strip() for name in names if name.strip()]


def _eval_section_required(
    rule: Rule,
    params: dict[str, Any],
    ctx: ComplianceContext,
) -> dict | None:
    """Setiap bagian wajib harus muncul pada teks atau heading dokumen."""
    names = _required_sections(params)
    if not names:
        return None
    texts = [str(item.get("text", "")) for item in _all_paragraphs(ctx.structure)]
    texts.extend(
        str(item.get("text", ""))
        for item in ctx.structure.get("headings") or []
        if isinstance(item, Mapping)
    )
    haystack = "\n".join(texts).casefold()
    missing = [name for name in names if name.casefold() not in haystack]
    if not missing:
        return None
    locator, page = _section_locator(ctx, 0)
    excerpt = f"Bagian wajib belum ditemukan: {', '.join(missing)}."
    return _finding(
        rule,
        ctx,
        title=f"Bagian wajib belum ditemukan: {', '.join(missing)}",
        description=_rule_description(rule, excerpt),
        locator=locator,
        draft_page=page,
        excerpt=excerpt,
    )


def _eval_page_numbering(
    rule: Rule,
    params: dict[str, Any],
    ctx: ComplianceContext,
) -> dict | None:
    """Penomoran halaman harus ada dan sesuai posisi/format bila diminta."""
    actual = ctx.measurement.get("page_numbers")
    info = actual if isinstance(actual, Mapping) else {}
    present = bool(info.get("present"))
    required = params.get("required", params.get("present", True))
    position = params.get("position")
    expected_format = params.get("format")
    problem: str | None = None
    if required and not present:
        problem = "Penomoran halaman tidak terdeteksi pada dokumen."
    elif present and isinstance(position, str) and info.get("position") != position:
        problem = f"Posisi nomor halaman {info.get('position')}; wajib {position}."
    elif present and isinstance(expected_format, str) and info.get("format") != expected_format:
        problem = f"Format nomor halaman {info.get('format')}; wajib {expected_format}."
    if problem is None:
        return None
    locator, page = _section_locator(ctx, 0)
    return _finding(
        rule,
        ctx,
        title=rule.title or "Penomoran halaman belum sesuai",
        description=_rule_description(rule, problem),
        locator=locator,
        draft_page=page,
        excerpt=problem,
    )


def _title_paragraph(ctx: ComplianceContext) -> dict[str, Any] | None:
    """Paragraf pertama tidak kosong sebagai judul usulan."""
    paragraphs = _all_paragraphs(ctx.structure)
    for paragraph in paragraphs:
        if str(paragraph.get("text", "")).strip():
            return paragraph
    return None


def _title_violation(text: str, params: dict[str, Any]) -> str | None:
    """Periksa jumlah kata dan pola judul; kembalikan pesan pelanggaran."""
    words = len(text.split())
    maximum = _int_number(params.get("max_words", params.get("max")))
    minimum = _int_number(params.get("min_words", params.get("min")))
    if maximum is not None and words > maximum:
        return f"Judul {words} kata; maksimum {maximum} kata."
    if minimum is not None and words < minimum:
        return f"Judul {words} kata; minimal {minimum} kata."
    pattern = params.get("pattern", params.get("regex"))
    if isinstance(pattern, str) and pattern:
        try:
            matched = re.search(pattern, text) is not None
        except re.error:
            matched = True
        if not matched:
            return f"Judul tidak cocok dengan pola {pattern}."
    return None


def _eval_title_format(rule: Rule, params: dict[str, Any], ctx: ComplianceContext) -> dict | None:
    """Judul usulan memenuhi batas kata atau pola yang diminta."""
    title_paragraph = _title_paragraph(ctx)
    if title_paragraph is None:
        return None
    text = str(title_paragraph.get("text", "")).strip()
    problem = _title_violation(text, params)
    if problem is None:
        return None
    index = _int_number(title_paragraph.get("index")) or 0
    locator, page = _paragraph_locator(ctx, index)
    excerpt = _clean(f"Judul: {text}", EXCERPT_MAX)
    return _finding(
        rule,
        ctx,
        title=rule.title or "Format judul belum sesuai",
        description=_rule_description(rule, problem),
        locator=locator,
        draft_page=page,
        excerpt=excerpt,
    )


def _eval_min_references(rule: Rule, params: dict[str, Any], ctx: ComplianceContext) -> dict | None:
    """Jumlah entri daftar pustaka memenuhi ambang minimal."""
    minimum = _int_number(params.get("min", params.get("min_references", params.get("value"))))
    if minimum is None:
        return None
    if ctx.blocks is None:
        return None
    style = ctx.style if ctx.style in {"apa", "ieee", "auto"} else "auto"
    outcome = crosscheck_blocks(ctx.blocks, style)
    count = len(outcome.get("bibliography") or [])
    if count >= minimum:
        return None
    locator, page = _last_locator(ctx)
    excerpt = f"Daftar pustaka berisi {count} entri; minimal {minimum}."
    return _finding(
        rule,
        ctx,
        title=rule.title or f"Rujukan kurang dari {minimum}",
        description=_rule_description(rule, excerpt),
        locator=locator,
        draft_page=page,
        excerpt=excerpt,
    )


_EVALUATORS: dict[
    str,
    Callable[[Rule, dict[str, Any], ComplianceContext], dict[str, Any] | None],
] = {
    "margin_min": _eval_margin,
    "page_size": _eval_page_size,
    "font_family": _eval_font_family,
    "font_size": _eval_font_size,
    "line_spacing": _eval_line_spacing,
    "page_limit": _eval_page_limit,
    "section_required": _eval_section_required,
    "page_numbering": _eval_page_numbering,
    "title_format": _eval_title_format,
    "min_references": _eval_min_references,
}


def evaluate_compliance(
    rules: Sequence[Rule],
    *,
    measurement: Mapping[str, Any],
    structure: Mapping[str, Any],
    document_format: str,
    blocks: Sequence[TextBlock] | None = None,
    style: str = "auto",
) -> dict[str, Any]:
    """Jalankan seluruh aturan deterministik dan kumpulkan temuan."""
    context = ComplianceContext(
        measurement=measurement,
        structure=structure,
        document_format=document_format,
        blocks=blocks,
        style=style,
    )
    checked = 0
    skipped: list[dict[str, str]] = []
    findings: list[dict[str, Any]] = []
    for rule in rules:
        if rule.check_method == CheckMethod.MODEL or str(rule.check_method).endswith("model"):
            skipped.append({"code": rule.code, "reason": "check_method=model"})
            continue
        kind, params = _normalize_kind(rule)
        evaluator = _EVALUATORS.get(str(kind)) if kind else None
        if evaluator is None:
            skipped.append({"code": rule.code, "reason": "unsupported_rule"})
            continue
        checked += 1
        finding = evaluator(rule, params, context)
        if finding is not None:
            findings.append(finding)
    return {"checked_rules": checked, "skipped_rules": skipped, "findings": findings}
