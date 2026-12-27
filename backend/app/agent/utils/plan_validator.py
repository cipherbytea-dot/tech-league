"""Penggabungan rencana model ke daftar langkah kanonik (Tugas 1 Fase 3).

Validasi murni: tanpa jaringan, tanpa basis data, tanpa model AI. Daftar
langkah kanonik selalu dipakai utuh; model hanya boleh mengisi label dan alasan
untuk action yang dikenal, tidak boleh menambah atau menghapus langkah.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.services.run_plan import CANONICAL_PLAN_STEPS
from app.tools import TOOL_CATALOG, TOOL_NAMES

CANONICAL_ACTIONS: frozenset[str] = frozenset(action for action, _ in CANONICAL_PLAN_STEPS)
DEFAULT_LABELS: dict[str, str] = {
    **{entry.name: entry.label for entry in TOOL_CATALOG},
    **dict(CANONICAL_PLAN_STEPS),
}
MAX_LABEL_LENGTH = 80
MAX_REASON_LENGTH = 240


@dataclass(frozen=True)
class PlanValidationResult:
    """Langkah kanonik lengkap beserta daftar masukan model yang diabaikan."""

    steps: list[dict[str, str]]
    dropped: list[str]


def _clean_text(value: Any, max_length: int) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:max_length]


def _action_of(raw: Any) -> str:
    if not isinstance(raw, dict):
        return ""
    action = raw.get("action")
    return action.strip() if isinstance(action, str) else ""


def _model_overrides(raw_steps: list[Any]) -> tuple[dict[str, dict[str, str]], list[str]]:
    overrides: dict[str, dict[str, str]] = {}
    dropped: list[str] = []
    for raw in raw_steps:
        if not isinstance(raw, dict):
            dropped.append("item_bukan_objek")
            continue
        action = _action_of(raw)
        if action not in TOOL_NAMES and action not in CANONICAL_ACTIONS:
            dropped.append("action_tidak_dikenal")
            continue
        if action not in CANONICAL_ACTIONS:
            dropped.append(f"tidak_kanonik:{action}")
            continue
        if action in overrides:
            dropped.append(f"duplikat:{action}")
            continue
        label = _clean_text(raw.get("label"), MAX_LABEL_LENGTH)
        reason = _clean_text(raw.get("reason"), MAX_REASON_LENGTH)
        overrides[action] = {
            "label": label or DEFAULT_LABELS.get(action, action),
            "reason": reason,
        }
    return overrides, dropped


def validate_model_plan(
    payload: Any,
    *,
    has_references: bool = True,
) -> PlanValidationResult:
    """Gabungkan label/alasan model ke seluruh langkah kanonik.

    ``has_references`` dipertahankan demi kompatibilitas pemanggil; status
    ``skipped`` untuk langkah tidak relevan ditentukan saat eksekusi.
    """
    del has_references
    if not isinstance(payload, dict) or not isinstance(payload.get("steps"), list):
        return PlanValidationResult(steps=[], dropped=["payload_tidak_valid"])
    overrides, dropped = _model_overrides(list(payload["steps"]))
    steps: list[dict[str, str]] = []
    for action, default_label in CANONICAL_PLAN_STEPS:
        override = overrides.get(action)
        steps.append(
            {
                "action": action,
                "label": override["label"] if override else default_label,
                "reason": override["reason"] if override else "",
            }
        )
    return PlanValidationResult(steps=steps, dropped=dropped)
