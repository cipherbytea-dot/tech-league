"""Pemeriksaan kepatuhan format 1b: aturan ruleset vs pengukuran format.

Membandingkan aturan berkategori ``format`` dengan keluaran ``measure_format``
(§6.2) sesuai ``docs/KONTRAK_API.md`` §6.4. Murni terhadap data: tanpa jaringan,
tanpa model AI, tanpa basis data. Aturan ``model`` dan aturan non-format
(angka/sitasi/administratif) dilewati dan dilaporkan beserta alasannya.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.db.models import CheckMethod, Rule
from app.services.document_text import TextBlock

A4_WIDTH_CM = 21.0
A4_HEIGHT_CM = 29.7
_SIZE_TOLERANCE_CM = 0.1
_VALUE_TOLERANCE = 0.01
_MARGIN_SIDE_BY_CODE = {
    "MARGIN_KIRI_MIN": "left",
    "MARGIN_ATAS_MIN": "top",
    "MARGIN_KANAN_MIN": "right",
    "MARGIN_BAWAH_MIN": "bottom",
}
_MARGIN_LABEL = {"left": "kiri", "top": "atas", "right": "kanan", "bottom": "bawah"}
ComplianceCheck = Callable[[Rule, dict[str, Any]], list[dict[str, Any]]]
TextComplianceCheck = Callable[[Rule, list[TextBlock]], list[dict[str, Any]]]


def _cm(value: float) -> str:
    """Sentimeter dengan koma desimal untuk deskripsi temuan."""
    return f"{value:.2f}".replace(".", ",")


def _number(value: float) -> str:
    """Angka dengan koma desimal; bilangan bulat tanpa desimal."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _finding(
    rule: Rule,
    *,
    title: str,
    description: str,
    section_index: int,
    action: str | None,
    params: dict[str, Any],
) -> dict[str, Any]:
    """Bentuk temuan format; bukti menunjuk bagian tanpa kutipan teks."""
    return {
        "code": rule.code,
        "title": title,
        "description": description,
        "severity": rule.severity.value,
        "confidence": "pasti",
        "evidence": {
            "guide_page": rule.guide_page,
            "draft_page": None,
            "draft_locator": {"section": section_index, "paragraph": 0, "char": 0},
            "excerpt": None,
        },
        "proposal": {"action": action, "params": params} if action else None,
    }


def _check_margin(rule: Rule, measurements: dict[str, Any], side: str) -> list[dict[str, Any]]:
    minimum = rule.params.get("min_cm")
    if not _is_number(minimum):
        return []
    label = _MARGIN_LABEL[side]
    worst: tuple[float, int] | None = None
    for section in measurements.get("sections") or []:
        margins = section.get("margins_cm") or {}
        actual = margins.get(side)
        if not _is_number(actual):
            continue
        if actual < minimum and (worst is None or actual < worst[0]):
            worst = (float(actual), int(section.get("index") or 0))
    if worst is None:
        return []
    actual, section_index = worst
    return [
        _finding(
            rule,
            title=f"Margin {label} di bawah ketentuan",
            description=(
                f"Margin {label} terukur {_cm(actual)} cm, minimum {_cm(float(minimum))} cm "
                f"pada bagian {section_index + 1}."
            ),
            section_index=section_index,
            action="set_margin",
            params={"side": side, "cm": float(minimum)},
        )
    ]


def _check_paper_size(rule: Rule, measurements: dict[str, Any]) -> list[dict[str, Any]]:
    if rule.params.get("paper_size") != "A4":
        return []
    for section in measurements.get("sections") or []:
        size = section.get("page_size_cm") or {}
        width = size.get("width")
        height = size.get("height")
        if not _is_number(width) or not _is_number(height):
            continue
        if abs(width - A4_WIDTH_CM) > _SIZE_TOLERANCE_CM or abs(height - A4_HEIGHT_CM) > (
            _SIZE_TOLERANCE_CM
        ):
            section_index = int(section.get("index") or 0)
            return [
                _finding(
                    rule,
                    title="Ukuran halaman bukan A4",
                    description=(
                        f"Ukuran halaman terukur {_cm(width)} × {_cm(height)} cm pada bagian "
                        f"{section_index + 1}, seharusnya A4 (21 × 29,7 cm)."
                    ),
                    section_index=section_index,
                    action=None,
                    params={},
                )
            ]
    return []


def _check_font_name(rule: Rule, measurements: dict[str, Any]) -> list[dict[str, Any]]:
    expected = rule.params.get("family")
    if not isinstance(expected, str) or not expected.strip():
        return []
    typography = measurements.get("typography") or {}
    actual = typography.get("default_font")
    if not isinstance(actual, str) or not actual.strip():
        return []
    if actual.strip().casefold() == expected.strip().casefold():
        return []
    return [
        _finding(
            rule,
            title="Jenis huruf badan tidak sesuai",
            description=f"Huruf badan terukur '{actual}', seharusnya '{expected}'.",
            section_index=0,
            action="set_font_family",
            params={"family": expected},
        )
    ]


def _check_font_size(rule: Rule, measurements: dict[str, Any]) -> list[dict[str, Any]]:
    expected = rule.params.get("pt")
    if not _is_number(expected):
        return []
    typography = measurements.get("typography") or {}
    actual = typography.get("default_size_pt")
    if not _is_number(actual):
        return []
    if abs(actual - float(expected)) < _VALUE_TOLERANCE:
        return []
    return [
        _finding(
            rule,
            title="Ukuran huruf badan tidak sesuai",
            description=(
                f"Ukuran huruf terukur {_number(float(actual))} pt, "
                f"seharusnya {_number(float(expected))} pt."
            ),
            section_index=0,
            action="set_font_size",
            params={"pt": float(expected)},
        )
    ]


def _check_line_spacing(rule: Rule, measurements: dict[str, Any]) -> list[dict[str, Any]]:
    expected = rule.params.get("value")
    if not _is_number(expected):
        return []
    target = float(expected)
    worst: tuple[float, int] | None = None
    for spacing in measurements.get("spacing") or []:
        actual = spacing.get("line_spacing")
        if not _is_number(actual):
            continue
        if abs(actual - target) >= _VALUE_TOLERANCE:
            if worst is None or abs(actual - target) > abs(worst[0] - target):
                worst = (float(actual), int(spacing.get("section_index") or 0))
    if worst is None:
        return []
    actual, section_index = worst
    return [
        _finding(
            rule,
            title="Spasi baris tidak sesuai",
            description=(
                f"Spasi baris terukur {_number(actual)} pada bagian {section_index + 1}, "
                f"seharusnya {_number(target)}."
            ),
            section_index=section_index,
            action="set_line_spacing",
            params={"value": target},
        )
    ]


def _check_max_pages(rule: Rule, measurements: dict[str, Any]) -> list[dict[str, Any]]:
    maximum = rule.params.get("max")
    if not _is_number(maximum):
        return []
    page_count = measurements.get("page_count")
    if not _is_number(page_count):
        return []
    if page_count <= maximum:
        return []
    return [
        _finding(
            rule,
            title="Jumlah halaman melebihi batas",
            description=(f"Proposal {int(page_count)} halaman, maksimum {int(maximum)} halaman."),
            section_index=0,
            action=None,
            params={},
        )
    ]


_CHECKS: dict[str, ComplianceCheck] = {
    "PAPER_SIZE": _check_paper_size,
    "FONT_NAME": _check_font_name,
    "FONT_SIZE": _check_font_size,
    "LINE_SPACING": _check_line_spacing,
    "MAX_PAGES": _check_max_pages,
}
for _code, _side in _MARGIN_SIDE_BY_CODE.items():
    _CHECKS[_code] = lambda rule, measurements, side=_side: _check_margin(rule, measurements, side)


def _normalized(text: str) -> str:
    return " ".join(text.casefold().split())


def _keywords(rule: Rule) -> list[str]:
    raw = rule.params.get("keywords")
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if isinstance(item, str) and item.strip()]


def _text_finding(
    rule: Rule,
    *,
    title: str,
    description: str,
    block: TextBlock | None,
) -> dict[str, Any]:
    """Temuan berbasis teks; kutipan proposal tidak disalin ke temuan."""
    return {
        "code": rule.code,
        "title": title,
        "description": description,
        "severity": rule.severity.value,
        "confidence": "pasti",
        "evidence": {
            "guide_page": rule.guide_page,
            "draft_page": block.page if block is not None else None,
            "draft_locator": {
                "section": block.section_index if block is not None else 0,
                "paragraph": block.paragraph_index if block is not None else 0,
                "char": 0,
            },
            "excerpt": None,
        },
        "proposal": None,
    }


def _check_required_sections(rule: Rule, blocks: list[TextBlock]) -> list[dict[str, Any]]:
    raw = rule.params.get("sections")
    if not isinstance(raw, list):
        return []
    sections = [str(item) for item in raw if isinstance(item, str) and item.strip()]
    texts = [_normalized(block.text) for block in blocks]
    missing = [name for name in sections if not any(_normalized(name) in text for text in texts)]
    if not missing:
        return []
    return [
        _text_finding(
            rule,
            title="Bagian wajib belum ditemukan",
            description=("Bagian berikut tidak ditemukan pada draf: " + ", ".join(missing) + "."),
            block=blocks[0] if blocks else None,
        )
    ]


def _check_keywords_present(rule: Rule, blocks: list[TextBlock]) -> list[dict[str, Any]]:
    keywords = _keywords(rule)
    if not keywords:
        return []
    texts = [_normalized(block.text) for block in blocks]
    if any(_normalized(keyword) in text for keyword in keywords for text in texts):
        return []
    return [
        _text_finding(
            rule,
            title="Unsur wajib belum ditemukan",
            description=f"Ketentuan '{rule.title}' belum ditemukan pada draf.",
            block=blocks[0] if blocks else None,
        )
    ]


def _check_cpmk(rule: Rule, blocks: list[TextBlock]) -> list[dict[str, Any]]:
    keyword = _normalized(str(rule.params.get("keyword") or "CPMK"))
    minimum = rule.params.get("min_items")
    if not keyword or not _is_number(minimum):
        return []
    count = sum(1 for block in blocks if keyword in _normalized(block.text))
    if count >= int(minimum):
        return []
    return [
        _text_finding(
            rule,
            title="Butir CPMK belum mencukupi",
            description=(f"CPMK yang ditemukan {count} butir, minimal {int(minimum)} butir."),
            block=blocks[0] if blocks else None,
        )
    ]


_TEXT_CHECKS: dict[str, TextComplianceCheck] = {
    "STRUCTURE_SECTIONS": _check_required_sections,
    "REQUIRED_SECTIONS": _check_required_sections,
    "CPMK_PRESENT": _check_cpmk,
    "ASSESSMENT_PRESENT": _check_keywords_present,
    "MODULE_PRESENT": _check_keywords_present,
    "ADMIN_PARTNER_LETTER": _check_keywords_present,
    "ADMIN_CONSENT": _check_keywords_present,
}


def needs_text_blocks(rules: list[Rule]) -> bool:
    """True bila ada aturan aktif yang memerlukan pembacaan teks draf."""
    return any(
        rule.check_method != CheckMethod.MODEL and rule.code in _TEXT_CHECKS for rule in rules
    )


def _skip_reason(rule: Rule) -> str:
    """Alasan jujur mengapa sebuah aturan tidak diperiksa di sini."""
    if rule.check_method == CheckMethod.MODEL:
        return "check_method=model"
    if rule.category != "format":
        return f"kategori '{rule.category}' bukan format"
    return "pemeriksaan format belum didukung"


def check_format_compliance(
    rules: list[Rule],
    measurements: dict[str, Any],
    *,
    blocks: list[TextBlock] | None = None,
) -> dict[str, Any]:
    """Periksa aturan terhadap pengukuran dan teks draf; keluaran §6.4.

    Aturan format memakai ``measurements``; aturan struktur/administratif
    memakai ``blocks`` bila tersedia. Tanpa ``blocks`` aturan teks dilewati
    dengan alasan jujur. Satu aturan menghasilkan maksimal satu temuan.
    """
    findings: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    checked = 0
    for rule in rules:
        if rule.check_method == CheckMethod.MODEL:
            skipped.append({"code": rule.code, "reason": "check_method=model"})
            continue
        check = _CHECKS.get(rule.code)
        if check is not None:
            checked += 1
            findings.extend(check(rule, measurements))
            continue
        text_check = _TEXT_CHECKS.get(rule.code)
        if text_check is None:
            skipped.append({"code": rule.code, "reason": _skip_reason(rule)})
            continue
        if blocks is None:
            skipped.append({"code": rule.code, "reason": "teks dokumen tidak tersedia"})
            continue
        checked += 1
        findings.extend(text_check(rule, blocks))
    return {"checked_rules": checked, "skipped_rules": skipped, "findings": findings}


__all__ = ["check_format_compliance", "needs_text_blocks"]
