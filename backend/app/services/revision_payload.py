"""Validasi payload sunting Persetujuan Final terhadap aksi revisi yang diizinkan.

Kontrak ``docs/KONTRAK_API.md`` §6.11 membatasi ``write_revision`` pada lima
aksi. Payload ``edit`` dari peneliti wajib lolos skema yang sama sebelum
disimpan ke ``approvals.edited_payload``. Validasi ini murni: tanpa jaringan,
tanpa model AI.
"""

from __future__ import annotations

from typing import Any

POLICY_VIOLATION = "POLICY_VIOLATION"

MARGIN_SIDES = frozenset({"top", "right", "bottom", "left"})
CITATION_STYLES = frozenset({"apa", "ieee"})
MIN_MARGIN_CM = 0.0
MAX_MARGIN_CM = 10.0
MIN_FONT_SIZE_PT = 6.0
MAX_FONT_SIZE_PT = 24.0
MIN_LINE_SPACING = 1.0
MAX_LINE_SPACING = 3.0


class InvalidEditPayload(ValueError):
    """Payload sunting tidak memenuhi skema aksi revisi kontrak §6.11."""


def _require_object(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise InvalidEditPayload("edited_payload wajib berupa objek aksi.")
    return payload


def _require_action(payload: dict[str, Any]) -> str:
    action = payload.get("action")
    if not isinstance(action, str) or not action:
        raise InvalidEditPayload("edited_payload.action wajib berupa teks tidak kosong.")
    return action


def _require_params(payload: dict[str, Any]) -> dict[str, Any]:
    params = payload.get("params")
    if not isinstance(params, dict):
        raise InvalidEditPayload("edited_payload.params wajib berupa objek.")
    return params


def _number(params: dict[str, Any], field: str) -> float:
    value = params.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidEditPayload(f"params.{field} wajib berupa angka.")
    return float(value)


def _bounded(params: dict[str, Any], field: str, low: float, high: float) -> float:
    value = _number(params, field)
    if value < low or value > high:
        raise InvalidEditPayload(f"params.{field} di luar batas {low} sampai {high}.")
    return value


def _text(params: dict[str, Any], field: str) -> str:
    value = params.get(field)
    if not isinstance(value, str) or not value.strip():
        raise InvalidEditPayload(f"params.{field} wajib berupa teks tidak kosong.")
    return value.strip()


def _normalize_set_margin(params: dict[str, Any]) -> dict[str, Any]:
    side = _text(params, "side")
    if side not in MARGIN_SIDES:
        raise InvalidEditPayload("params.side harus salah satu top, right, bottom, left.")
    return {"side": side, "cm": _bounded(params, "cm", MIN_MARGIN_CM, MAX_MARGIN_CM)}


def _normalize_set_font_family(params: dict[str, Any]) -> dict[str, Any]:
    return {"family": _text(params, "family")}


def _normalize_set_font_size(params: dict[str, Any]) -> dict[str, Any]:
    return {"pt": _bounded(params, "pt", MIN_FONT_SIZE_PT, MAX_FONT_SIZE_PT)}


def _normalize_set_line_spacing(params: dict[str, Any]) -> dict[str, Any]:
    return {"value": _bounded(params, "value", MIN_LINE_SPACING, MAX_LINE_SPACING)}


def _normalize_citation_style(params: dict[str, Any]) -> dict[str, Any]:
    style = _text(params, "style")
    if style not in CITATION_STYLES:
        raise InvalidEditPayload("params.style harus apa atau ieee.")
    return {"style": style}


_NORMALIZERS = {
    "set_margin": _normalize_set_margin,
    "set_font_family": _normalize_set_font_family,
    "set_font_size": _normalize_set_font_size,
    "set_line_spacing": _normalize_set_line_spacing,
    "normalize_citation_style": _normalize_citation_style,
}


def validate_edit_payload(payload: Any) -> dict[str, Any]:
    """Kembalikan payload aksi yang ternormalisasi atau angkat galat izin.

    ``edited_payload`` harus berupa ``{"action": ..., "params": {...}}`` dengan
    ``action`` dari daftar §6.11. Nilai di luar batas menghasilkan
    ``InvalidEditPayload`` yang dipetakan endpoint menjadi ``422 POLICY_VIOLATION``.
    """
    body = _require_object(payload)
    action = _require_action(body)
    normalizer = _NORMALIZERS.get(action)
    if normalizer is None:
        raise InvalidEditPayload(f"Aksi revisi tidak diizinkan: {action}.")
    params = _require_params(body)
    return {"action": action, "params": normalizer(params)}
