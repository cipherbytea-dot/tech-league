"""Alat `find_replacement`: cari artikel pengganti yang terverifikasi ada.

Kontrak ``docs/KONTRAK_API.md`` §6.10. Tidak pernah menulis referensi dan tidak
pernah mengarang sitasi; hanya kandidat yang ditemukan minimal satu sumber.
Seluruh klien disuntik agar dapat diuji dengan rekaman respons tanpa jaringan.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from typing import Any

from app.services.crossref import normalize_doi
from app.services.http import UpstreamError
from app.services.reference_verification import ReferenceQuery, metadata_match
from app.tools.envelope import INTERNAL, INVALID_INPUT, ToolError, failure, success

TOOL_NAME = "find_replacement"
REASONS = {"not_found", "retracted"}
MIN_LIMIT = 1
MAX_LIMIT = 100
MAX_SEARCH_TITLE = 250
REPLACEMENT_REASON = "topik serupa"
TITLE_WEIGHT = 0.7
AUTHORS_WEIGHT = 0.2
YEAR_WEIGHT = 0.1
SOURCE_ORDER = ("crossref", "openalex", "doaj")


def _field(reference: Any, name: str) -> Any:
    if isinstance(reference, Mapping):
        return reference.get(name)
    return getattr(reference, name, None)


def _limit(value: Any) -> int:
    if value is None:
        return 5
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolError(INVALID_INPUT, "limit wajib berupa bilangan bulat.")
    if not MIN_LIMIT <= value <= MAX_LIMIT:
        raise ToolError(INVALID_INPUT, f"limit harus di antara {MIN_LIMIT} dan {MAX_LIMIT}.")
    return value


def _search_title(reference: Any) -> str | None:
    """Judul pencarian; bila kosong, pakai potongan awal teks pustaka."""
    title = _field(reference, "title")
    if isinstance(title, str) and title.strip():
        return title.strip()[:MAX_SEARCH_TITLE]
    raw = _field(reference, "raw_text")
    if isinstance(raw, str) and raw.strip():
        return " ".join(raw.split())[:MAX_SEARCH_TITLE]
    return None


def _query_of(reference: Any) -> ReferenceQuery:
    def text(name: str) -> str | None:
        value = _field(reference, name)
        return value.strip() if isinstance(value, str) and value.strip() else None

    year = _field(reference, "year")
    return ReferenceQuery(
        raw_text=str(_field(reference, "raw_text") or ""),
        doi=text("doi"),
        title=text("title"),
        authors=text("authors"),
        year=year if isinstance(year, int) else None,
        journal=text("journal"),
    )


def _score(reference: ReferenceQuery, candidate: Mapping[str, Any]) -> int:
    """Skor kecocokan metadata 0–100, dibulatkan ke bilangan bulat."""
    match = metadata_match(reference, candidate)
    weighted = (
        TITLE_WEIGHT * float(match.get("title") or 0.0)
        + AUTHORS_WEIGHT * float(match.get("authors") or 0.0)
        + YEAR_WEIGHT * (1.0 if match.get("year_match") else 0.0)
    )
    return max(0, min(100, round(weighted * 100)))


def _candidate_payload(
    source: str,
    candidate: Mapping[str, Any],
    reference: ReferenceQuery,
) -> dict[str, Any] | None:
    title = candidate.get("title")
    if not isinstance(title, str) or not title.strip():
        return None
    if bool(candidate.get("is_retracted")) or bool(candidate.get("retracted")):
        return None
    doi = candidate.get("doi")
    authors = candidate.get("authors")
    names = [str(author) for author in authors if author] if isinstance(authors, list) else []
    payload = {
        "source": source,
        "doi": normalize_doi(str(doi)) if doi else None,
        "title": title.strip(),
        "authors": names,
        "year": candidate.get("year") if isinstance(candidate.get("year"), int) else None,
        "journal": candidate.get("journal") or candidate.get("venue"),
        "reason": REPLACEMENT_REASON,
        "metadata_match_score": _score(reference, candidate),
    }
    return payload


async def _search_source(
    source: str,
    client: Any,
    title: str,
    reference: ReferenceQuery,
    limit: int,
) -> list[dict[str, Any]]:
    """Kueri satu sumber; kegagalan layanan tidak menghentikan sumber lain."""
    if client is None:
        return []
    try:
        if source == "crossref":
            response = await client.query(
                mode="search",
                title=title,
                authors=reference.authors,
                year=None,
                limit=limit,
                force_refresh=False,
            )
        else:
            response = await client.query(title=title, limit=limit)
    except (UpstreamError, ValueError):
        return []
    candidates = response.get("candidates") if isinstance(response, Mapping) else None
    if not isinstance(candidates, list):
        return []
    ref_doi = normalize_doi(reference.doi) if reference.doi else None
    results: list[dict[str, Any]] = []
    for item in candidates:
        if not isinstance(item, Mapping):
            continue
        payload = _candidate_payload(source, item, reference)
        if payload is None:
            continue
        if ref_doi and payload["doi"] == ref_doi:
            continue
        results.append(payload)
    return results


def _deduplicate(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Buang duplikat lintas sumber berdasarkan DOI lalu judul ternormalisasi."""
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for candidate in candidates:
        key = candidate["doi"] or " ".join(str(candidate["title"]).casefold().split())
        if key in seen:
            continue
        seen.add(key)
        unique.append(candidate)
    return unique


async def find_replacement(
    reference: Any,
    *,
    reason: str,
    limit: int = 5,
    crossref: Any = None,
    openalex: Any = None,
    doaj: Any = None,
) -> dict[str, Any]:
    """Cari kandidat pengganti dari tiga sumber dengan amplop kontrak §6.0."""
    started = time.perf_counter()
    if reason not in REASONS:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "reason wajib not_found atau retracted."),
            started,
        )
    try:
        safe_limit = _limit(limit)
        query = _query_of(reference)
        title = _search_title(reference)
        searched: list[str] = []
        found: list[dict[str, Any]] = []
        clients = {"crossref": crossref, "openalex": openalex, "doaj": doaj}
        if title:
            for source in SOURCE_ORDER:
                client = clients[source]
                if client is None:
                    continue
                searched.append(source)
                found.extend(await _search_source(source, client, title, query, safe_limit))
        candidates = _deduplicate(found)
        candidates.sort(
            key=lambda item: (
                -int(item["metadata_match_score"]),
                SOURCE_ORDER.index(str(item["source"])),
                str(item["title"]).casefold(),
            )
        )
        data = {
            "candidates": candidates,
            "searched_sources": searched,
            "none_found": not candidates,
        }
        return success(TOOL_NAME, data, started)
    except ToolError as error:
        return failure(TOOL_NAME, error, started)
    except Exception:
        return failure(
            TOOL_NAME,
            ToolError(INTERNAL, "Pencarian pengganti gagal karena kesalahan internal."),
            started,
        )


__all__ = ["TOOL_NAME", "find_replacement"]
