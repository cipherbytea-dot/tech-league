"""Amplop hasil alat dan galat berkode sesuai `docs/KONTRAK_API.md` §6.0."""

from __future__ import annotations

import time

DOCUMENT_NOT_FOUND = "DOCUMENT_NOT_FOUND"
REFERENCE_NOT_FOUND = "REFERENCE_NOT_FOUND"
INVALID_INPUT = "INVALID_INPUT"
PARSE_FAILED = "PARSE_FAILED"
UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"
RULESET_NOT_FOUND = "RULESET_NOT_FOUND"
UPSTREAM_TIMEOUT = "UPSTREAM_TIMEOUT"
UPSTREAM_RATE_LIMITED = "UPSTREAM_RATE_LIMITED"
UPSTREAM_UNAVAILABLE = "UPSTREAM_UNAVAILABLE"
APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
POLICY_VIOLATION = "POLICY_VIOLATION"
INTERNAL = "INTERNAL"


class ToolError(Exception):
    """Kegagalan alat yang sudah dipetakan ke kode galat kontrak."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


def elapsed_ms(started: float) -> int:
    """Selisih waktu sejak ``started`` dalam milidetik, tidak pernah negatif."""
    return max(0, round((time.perf_counter() - started) * 1000))


def success(tool: str, data: dict, started: float, *, cached: bool = False) -> dict:
    """Amplop berhasil dengan durasi dan status cache."""
    return {
        "ok": True,
        "tool": tool,
        "data": data,
        "error": None,
        "meta": {"duration_ms": elapsed_ms(started), "cached": cached},
    }


def failure(tool: str, error: ToolError, started: float) -> dict:
    """Amplop gagal dengan kode galat kontrak."""
    return {
        "ok": False,
        "tool": tool,
        "data": None,
        "error": {
            "code": error.code,
            "message": error.message,
            "retryable": error.retryable,
        },
        "meta": {"duration_ms": elapsed_ms(started), "cached": False},
    }
