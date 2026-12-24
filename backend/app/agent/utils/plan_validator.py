"""Validasi rencana kerja yang diusulkan model (Tugas 1 Fase 3).

Validasi murni: tanpa jaringan, tanpa basis data, tanpa model AI. Langkah yang
tidak valid dibuang dengan alasan berkode agar pemanggil dapat mencatat log
tanpa memuat isi proposal.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.services.final_approval import PLAN_ACTION
from app.tools import TOOL_CATALOG, TOOL_NAMES

ALLOWED_ACTIONS: frozenset[str] = TOOL_NAMES | {PLAN_ACTION}
READ_DEPENDENT_ACTIONS: frozenset[str] = frozenset(
    {"measure_format", "check_compliance", "crosscheck_citations", "check_numbers"}
)
REFERENCE_ACTIONS: frozenset[str] = frozenset(
    {"query_crossref", "query_openalex", "query_doaj", "find_replacement"}
)
DEFAULT_LABELS: dict[str, str] = {
    **{entry.name: entry.label for entry in TOOL_CATALOG},
    PLAN_ACTION: "Persetujuan Final",
}
MAX_LABEL_LENGTH = 80
MAX_REASON_LENGTH = 240
MAX_ESTIMATED_MS = 3_600_000


@dataclass(frozen=True)
class PlanValidationResult:
    """Langkah rencana yang lolos validasi beserta daftar penolakan."""

    steps: list[dict[str, Any]]
    dropped: list[str]


def _clean_text(value: Any, max_length: int) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:max_length]


def _dependency_violation(
    action: str,
    seen: set[str],
    *,
    has_references: bool,
    send_seen: bool,
) -> str | None:
    if send_seen:
        return "after_send_package"
    if action in READ_DEPENDENT_ACTIONS and "read_document" not in seen:
        return "missing_read_document"
    if action == "check_compliance" and "build_checklist" not in seen:
        return "missing_build_checklist"
    if action in REFERENCE_ACTIONS and not has_references:
        return "no_references"
    if action == "write_revision" and PLAN_ACTION not in seen:
        return "before_final_approval"
    return None


def validate_model_plan(payload: Any, *, has_references: bool) -> PlanValidationResult:
    """Saring langkah model: action dikenal, tanpa duplikat, dan urutan sah."""
    if not isinstance(payload, dict) or not isinstance(payload.get("steps"), list):
        return PlanValidationResult(steps=[], dropped=["payload_tidak_valid"])
    steps: list[dict[str, Any]] = []
    dropped: list[str] = []
    seen: set[str] = set()
    send_seen = False
    for raw in payload["steps"]:
        if not isinstance(raw, dict):
            dropped.append("item_bukan_objek")
            continue
        action = raw.get("action")
        if not isinstance(action, str) or action.strip() not in ALLOWED_ACTIONS:
            dropped.append("action_tidak_dikenal")
            continue
        action = action.strip()
        if action in seen:
            dropped.append(f"duplikat:{action}")
            continue
        violation = _dependency_violation(
            action,
            seen,
            has_references=has_references,
            send_seen=send_seen,
        )
        if violation is not None:
            dropped.append(f"{violation}:{action}")
            continue
        label = _clean_text(raw.get("label"), MAX_LABEL_LENGTH)
        step: dict[str, Any] = {
            "action": action,
            "label": label or DEFAULT_LABELS.get(action, action),
            "reason": _clean_text(raw.get("reason"), MAX_REASON_LENGTH),
        }
        estimated_ms = raw.get("estimated_ms")
        if estimated_ms is not None:
            valid_estimate = (
                not isinstance(estimated_ms, bool)
                and isinstance(estimated_ms, int)
                and 0 <= estimated_ms <= MAX_ESTIMATED_MS
            )
            if valid_estimate:
                step["estimated_ms"] = estimated_ms
            else:
                dropped.append(f"estimated_ms_tidak_valid:{action}")
        steps.append(step)
        seen.add(action)
        if action == "send_package":
            send_seen = True
    return PlanValidationResult(steps=steps, dropped=dropped)
