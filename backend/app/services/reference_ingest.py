"""Ingest daftar pustaka hasil ``crosscheck_citations`` menjadi ``ReferenceQuery``.

Murni: tanpa jaringan dan tanpa basis data, urutan masukan dipertahankan.
``journal`` tidak selalu disediakan lintas-cek; nilainya diambil dari sisa teks
setelah judul bila berpola jelas (bukan dikarang). Entri tanpa teks mentah
dilewati.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.services.reference_verification import ReferenceQuery

MAX_JOURNAL_LENGTH = 160
_NON_JOURNAL_PREFIXES = ("http", "doi", "10.")


def queries_from_bibliography(entries: Sequence[Mapping[str, Any]]) -> list[ReferenceQuery]:
    """Konversi entri ``bibliography`` §6.5 menjadi daftar kueri verifikasi."""
    queries: list[ReferenceQuery] = []
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        raw = entry.get("raw")
        if not isinstance(raw, str) or not raw.strip():
            continue
        raw_text = raw.strip()
        title = _text(entry.get("title"))
        journal = _text(entry.get("journal")) or _journal_from_raw(raw_text, title)
        queries.append(
            ReferenceQuery(
                raw_text=raw_text,
                doi=_text(entry.get("doi")),
                title=title,
                authors=_authors(entry.get("authors")),
                year=_year(entry.get("year")),
                journal=journal,
            )
        )
    return queries


def _text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _authors(value: Any) -> str | None:
    if isinstance(value, str):
        return _text(value)
    if not isinstance(value, Sequence):
        return None
    names = [_text(name) for name in value]
    joined = ", ".join(name for name in names if name)
    return joined or None


def _year(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _journal_from_raw(raw: str, title: str | None) -> str | None:
    """Ambil nama jurnal dari sisa setelah judul (sebelum koma/volume)."""
    if not title:
        return None
    index = raw.find(title)
    if index < 0:
        return None
    remainder = raw[index + len(title) :].lstrip(" .")
    if not remainder or remainder.casefold().startswith(_NON_JOURNAL_PREFIXES):
        return None
    segment = remainder.split(",", 1)[0].strip().rstrip(".")
    if not segment or len(segment) > MAX_JOURNAL_LENGTH:
        return None
    return segment


__all__ = ["MAX_JOURNAL_LENGTH", "queries_from_bibliography"]
