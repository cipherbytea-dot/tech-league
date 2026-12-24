"""Pemeriksa konsistensi angka 2.5: anggaran, durasi, anggota, dan judul.

Seluruh keputusan deterministik dan tanpa jaringan. Batas diambil dari aturan
ruleset yang sudah tersimpan, bukan ditanam di kode. Nilai yang tidak ditemukan
dilaporkan null dan tidak menghasilkan temuan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from rapidfuzz import fuzz

from app.db.models import Rule
from app.services.document_text import TextBlock

TITLE_THRESHOLD = 85
RUPIAH = re.compile(r"Rp\s*([\d.,]+)\s*(juta|jt|miliar|m)?", re.IGNORECASE)
DURATION = re.compile(r"\b(\d{1,3})\s*(?:bulan|bln)\b", re.IGNORECASE)
MEMBER = re.compile(
    r"(?:tim\s+terdiri\s+atas|jumlah\s+anggota\s+tim(?:\s+adalah)?|"
    r"anggota\s+tim(?:\s+sebanyak)?)\s+(\d{1,3})\s+orang",
    re.IGNORECASE,
)
COVER_TITLE = re.compile(r"^judul\s*[:\-]\s*(.+)$", re.IGNORECASE)
ABSTRACT_TITLE = re.compile(r"^judul\s+penelitian\s*[:\-]\s*(.+)$", re.IGNORECASE)
ATTACHMENT_TITLE = re.compile(r"^judul\s+(?:usulan|lampiran)\s*[:\-]\s*(.+)$", re.IGNORECASE)
CLAIMED = (
    "total anggaran",
    "anggaran yang diajukan",
    "anggaran diajukan",
    "total usulan",
)
HEADING_WORDS = {"abstrak", "abstract", "pendahuluan", "latar belakang", "metode"}

RULE_BUDGET = "MAX_BUDGET"
RULE_DURATION = "DURATION_MONTHS"
RULE_MEMBER_MAX = "MAX_TEAM_MEMBERS"
RULE_MEMBER_MIN = "MIN_TEAM_MEMBERS"
RULE_BUDGET_CONSISTENCY = "BUDGET_CONSISTENCY"
RULE_NUMBER_CONSISTENCY = "NUMBER_CONSISTENCY"


@dataclass(frozen=True)
class NumberLimits:
    """Batas angka yang dibaca dari aturan ruleset."""

    budget_ceiling: int | None
    duration_limit_months: int | None
    member_min: int | None
    member_max: int | None
    rules: dict[str, Rule]
    proposal_type: str | None = None


def _integer(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _proposal_type_value(proposal_type: object) -> str | None:
    """Normalkan enum atau teks jenis proposal; nilai kosong menjadi None."""
    if proposal_type is None:
        return None
    value = getattr(proposal_type, "value", proposal_type)
    return str(value).strip().casefold() or None


def _effective_params(rule: Rule, proposal_type: str | None) -> dict[str, object]:
    """Gabungkan params aturan dengan penimpaan ``by_proposal_type`` bila ada."""
    params = dict(rule.params or {})
    overrides = params.get("by_proposal_type")
    if proposal_type is None or not isinstance(overrides, dict):
        return params
    selected = overrides.get(proposal_type)
    if isinstance(selected, dict):
        params.update(selected)
    return params


def _param(rule: Rule, proposal_type: str | None, *names: str) -> int | None:
    params = _effective_params(rule, proposal_type)
    for name in names:
        value = _integer(params.get(name))
        if value is not None:
            return value
    return None


def limits_from_rules(
    rules: list[Rule],
    proposal_type: object | None = None,
) -> NumberLimits:
    """Petakan kode aturan kanonik ke batas angka; sadar jenis proposal."""
    mode = _proposal_type_value(proposal_type)
    mapped = {rule.code.upper(): rule for rule in rules}
    budget = mapped.get(RULE_BUDGET)
    duration = mapped.get(RULE_DURATION)
    member_max = mapped.get(RULE_MEMBER_MAX)
    member_min = mapped.get(RULE_MEMBER_MIN)
    return NumberLimits(
        budget_ceiling=_param(budget, mode, "max_idr", "max") if budget else None,
        duration_limit_months=_param(duration, mode, "months") if duration else None,
        member_min=_param(member_min, mode, "min_members", "min") if member_min else None,
        member_max=_param(member_max, mode, "max_members", "max") if member_max else None,
        rules=mapped,
        proposal_type=mode,
    )


def _rupiah(text: str) -> int | None:
    match = RUPIAH.search(text)
    if match is None:
        return None
    number = match.group(1).rstrip(".,")
    suffix = (match.group(2) or "").casefold()
    if "," in number:
        whole, fraction = number.rsplit(",", 1)
        number = whole.replace(".", "") + "." + fraction
    else:
        number = number.replace(".", "")
    try:
        value = float(number)
    except ValueError:
        return None
    if suffix in {"juta", "jt"}:
        value *= 1_000_000
    elif suffix in {"miliar", "m"}:
        value *= 1_000_000_000
    return int(round(value))


def _budget(
    blocks: list[TextBlock],
) -> tuple[int | None, int | None, TextBlock | None, list[TextBlock]]:
    claimed: int | None = None
    claimed_block: TextBlock | None = None
    items: list[TextBlock] = []
    for block in blocks:
        lowered = block.text.casefold()
        if "Rp" not in block.text:
            continue
        amount = _rupiah(block.text)
        if amount is None:
            continue
        if claimed is None and any(keyword in lowered for keyword in CLAIMED):
            claimed, claimed_block = amount, block
            continue
        before_rupiah = block.text.split("Rp", 1)[0]
        if ":" in before_rupiah:
            items.append(block)
    itemized = sum(_rupiah(block.text) or 0 for block in items) if items else None
    return claimed, itemized, claimed_block, items


def _durations(blocks: list[TextBlock]) -> list[tuple[int, TextBlock]]:
    found: list[tuple[int, TextBlock]] = []
    for block in blocks:
        for match in DURATION.finditer(block.text):
            found.append((int(match.group(1)), block))
    return found


def _member_count(blocks: list[TextBlock]) -> tuple[int | None, TextBlock | None]:
    for block in blocks:
        match = MEMBER.search(block.text)
        if match:
            return int(match.group(1)), block
    return None, None


def _titles(blocks: list[TextBlock]) -> tuple[dict[str, str | None], dict[str, TextBlock]]:
    titles: dict[str, str | None] = {"cover": None, "abstract": None, "attachment": None}
    sources: dict[str, TextBlock] = {}
    for block in blocks:
        if titles["abstract"] is None:
            match = ABSTRACT_TITLE.match(block.text)
            if match:
                titles["abstract"] = match.group(1).strip()
                sources["abstract"] = block
                continue
        if titles["attachment"] is None:
            match = ATTACHMENT_TITLE.match(block.text)
            if match:
                titles["attachment"] = match.group(1).strip()
                sources["attachment"] = block
                continue
        if titles["cover"] is None:
            match = COVER_TITLE.match(block.text)
            if match:
                titles["cover"] = match.group(1).strip()
                sources["cover"] = block
    if titles["cover"] is None:
        for block in blocks:
            if block.text.casefold() in HEADING_WORDS:
                continue
            if len(block.text) >= 20 and not block.text.rstrip().endswith(":"):
                titles["cover"] = block.text.strip()
                sources["cover"] = block
                break
    return titles, sources


def _title_key(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


def _title_score(first: str, second: str) -> int:
    return int(round(fuzz.token_set_ratio(_title_key(first), _title_key(second))))


def _finding(
    *,
    code: str,
    title: str,
    description: str,
    severity: str,
    block: TextBlock | None,
    rule: Rule | None,
    params: dict[str, Any],
) -> dict[str, Any]:
    evidence: dict[str, Any] = {
        "guide_page": rule.guide_page if rule is not None else None,
        "draft_page": block.page if block is not None else None,
        "draft_locator": {
            "section": block.section_index if block is not None else 0,
            "paragraph": block.paragraph_index if block is not None else 0,
            "char": 0,
        },
        "excerpt": block.text[:300] if block is not None else None,
    }
    return {
        "code": code,
        "title": title,
        "description": description,
        "severity": severity,
        "confidence": "pasti",
        "evidence": evidence,
        "proposal": {"action": "review_number", "params": params},
    }


def _idr(value: int) -> str:
    """Format rupiah dengan titik ribuan untuk deskripsi temuan."""
    return f"Rp{value:,}".replace(",", ".")


def _mismatch(
    *,
    code: str,
    field: str,
    expected: object,
    actual: object,
    severity: str,
    block: TextBlock | None,
) -> dict[str, Any]:
    return {
        "code": code,
        "field": field,
        "expected": expected,
        "actual": actual,
        "severity": severity,
        "paragraph_index": block.paragraph_index if block is not None else None,
    }


def check_number_blocks(blocks: list[TextBlock], limits: NumberLimits) -> dict[str, Any]:
    """Periksa angka pada blok teks; keluaran mengikuti §6.6."""
    claimed, itemized, claimed_block, item_blocks = _budget(blocks)
    durations = _durations(blocks)
    member_count, member_block = _member_count(blocks)
    titles, title_sources = _titles(blocks)

    extracted = {
        "budget_total": claimed,
        "budget_itemized_total": itemized,
        "budget_ceiling": limits.budget_ceiling,
        "duration_months": durations[0][0] if durations else None,
        "duration_limit_months": limits.duration_limit_months,
        "member_count": member_count,
        "member_min": limits.member_min,
        "member_max": limits.member_max,
        "titles": titles,
    }
    mismatches: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []

    if (
        claimed is not None
        and limits.budget_ceiling is not None
        and claimed > limits.budget_ceiling
    ):
        mismatches.append(
            _mismatch(
                code="BUDGET_OVER_CEILING",
                field="budget_total",
                expected=limits.budget_ceiling,
                actual=claimed,
                severity="penggugur",
                block=claimed_block,
            )
        )
        findings.append(
            _finding(
                code="BUDGET_OVER_CEILING",
                title="Anggaran melebihi plafon",
                description=(
                    f"Anggaran yang diajukan {_idr(claimed)} melebihi plafon "
                    f"{_idr(limits.budget_ceiling)}."
                ),
                severity="penggugur",
                block=claimed_block,
                rule=limits.rules.get(RULE_BUDGET),
                params={"field": "budget_total", "ceiling_idr": limits.budget_ceiling},
            )
        )

    if claimed is not None and itemized is not None and claimed != itemized:
        item_block = item_blocks[0] if item_blocks else claimed_block
        mismatches.append(
            _mismatch(
                code="BUDGET_ITEM_MISMATCH",
                field="budget_itemized_total",
                expected=itemized,
                actual=claimed,
                severity="penggugur",
                block=item_block,
            )
        )
        findings.append(
            _finding(
                code="BUDGET_ITEM_MISMATCH",
                title="Rincian anggaran tidak sama dengan total",
                description=(
                    f"Rincian anggaran berjumlah {_idr(itemized)}, sedangkan total "
                    f"yang diajukan {_idr(claimed)}."
                ),
                severity="penggugur",
                block=item_block,
                rule=limits.rules.get(RULE_BUDGET_CONSISTENCY),
                params={"field": "budget_itemized_total", "claimed_idr": claimed},
            )
        )

    distinct_durations = sorted({value for value, _ in durations})
    if len(distinct_durations) > 1:
        first_value, first_block = durations[0]
        other = next(value for value in distinct_durations if value != first_value)
        mismatches.append(
            _mismatch(
                code="DURATION_INCONSISTENT",
                field="duration_months",
                expected=first_value,
                actual=other,
                severity="penggugur",
                block=first_block,
            )
        )
        findings.append(
            _finding(
                code="DURATION_INCONSISTENT",
                title="Durasi berbeda antarbagian",
                description=(
                    f"Durasi pelaksanaan tertulis {first_value} bulan dan "
                    f"{other} bulan pada bagian yang berbeda."
                ),
                severity="penggugur",
                block=first_block,
                rule=limits.rules.get(RULE_NUMBER_CONSISTENCY),
                params={"field": "duration_months", "values": distinct_durations},
            )
        )

    if durations and limits.duration_limit_months is not None:
        longest, longest_block = max(durations, key=lambda item: item[0])
        if longest > limits.duration_limit_months:
            mismatches.append(
                _mismatch(
                    code="DURATION_OVER_LIMIT",
                    field="duration_months",
                    expected=limits.duration_limit_months,
                    actual=longest,
                    severity="penggugur",
                    block=longest_block,
                )
            )
            findings.append(
                _finding(
                    code="DURATION_OVER_LIMIT",
                    title="Durasi melebihi batas",
                    description=(
                        f"Durasi {longest} bulan melebihi batas "
                        f"{limits.duration_limit_months} bulan."
                    ),
                    severity="penggugur",
                    block=longest_block,
                    rule=limits.rules.get(RULE_DURATION),
                    params={
                        "field": "duration_months",
                        "limit_months": limits.duration_limit_months,
                    },
                )
            )

    if member_count is not None:
        below = limits.member_min is not None and member_count < limits.member_min
        above = limits.member_max is not None and member_count > limits.member_max
        if below or above:
            expected = f"{limits.member_min or 0}-{limits.member_max or 'tanpa batas'}"
            rule_code = RULE_MEMBER_MIN if below else RULE_MEMBER_MAX
            mismatches.append(
                _mismatch(
                    code="MEMBER_COUNT_OUT_OF_RANGE",
                    field="member_count",
                    expected=expected,
                    actual=member_count,
                    severity="penggugur",
                    block=member_block,
                )
            )
            findings.append(
                _finding(
                    code="MEMBER_COUNT_OUT_OF_RANGE",
                    title="Jumlah anggota tim di luar rentang",
                    description=(
                        f"Jumlah anggota tim {member_count} orang, sedangkan "
                        f"rentang yang diizinkan {expected}."
                    ),
                    severity="penggugur",
                    block=member_block,
                    rule=limits.rules.get(rule_code),
                    params={"field": "member_count", "actual": member_count},
                )
            )

    title_problem = _title_mismatch(titles, title_sources)
    if title_problem is not None:
        score, expected, actual, block = title_problem
        mismatches.append(
            _mismatch(
                code="TITLE_MISMATCH",
                field="title",
                expected=expected,
                actual=actual,
                severity="catatan",
                block=block,
            )
        )
        findings.append(
            _finding(
                code="TITLE_MISMATCH",
                title="Judul tidak konsisten antarbagian",
                description=(
                    f"Judul pada bagian lain berbeda dari judul pembanding "
                    f"(skor kemiripan {score}, ambang {TITLE_THRESHOLD})."
                ),
                severity="catatan",
                block=block,
                rule=None,
                params={"field": "title", "score": score},
            )
        )

    return {"extracted": extracted, "mismatches": mismatches, "findings": findings}


def _title_mismatch(
    titles: dict[str, str | None],
    sources: dict[str, TextBlock],
) -> tuple[int, str, str, TextBlock | None] | None:
    pairs = (
        ("cover", "abstract"),
        ("cover", "attachment"),
        ("abstract", "attachment"),
    )
    worst: tuple[int, str, str, TextBlock | None] | None = None
    for first_key, second_key in pairs:
        first, second = titles[first_key], titles[second_key]
        if not first or not second:
            continue
        score = _title_score(first, second)
        if score >= TITLE_THRESHOLD:
            continue
        block = sources.get(second_key) or sources.get(first_key)
        if worst is None or score < worst[0]:
            worst = (score, first, second, block)
    return worst
