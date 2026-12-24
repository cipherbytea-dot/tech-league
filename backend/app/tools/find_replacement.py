"""Alat ``find_replacement``: cari artikel pengganti yang benar-benar ada.

Kontrak ``docs/KONTRAK_API.md`` §6.10. Alat hanya membaca baris referensi dan
menanyakan sumber metadata; tidak pernah menulis referensi atau mengarang
sitasi. Kandidat yang ditarik, duplikat, dan artikel asal dibuang.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from app.db.models import Reference
from app.services.crossref import CrossrefClient, normalize_doi, normalize_query
from app.services.http import UPSTREAM_TIMEOUT, UPSTREAM_UNAVAILABLE, UpstreamError
from app.services.openalex import OpenAlexClient
from app.services.reference_verification import ReferenceQuery, metadata_match
from app.tools.envelope import (
    INTERNAL,
    INVALID_INPUT,
    REFERENCE_NOT_FOUND,
    ToolError,
    failure,
    success,
)

TOOL_NAME = "find_replacement"
DEFAULT_LIMIT = 5
MAX_LIMIT = 20
TOTAL_TIMEOUT_SECONDS = 20
CANDIDATE_REASON = "topik serupa"
ALLOWED_REASONS = frozenset({"not_found", "retracted"})
TITLE_WEIGHT = 70
AUTHOR_WEIGHT = 10
JOURNAL_WEIGHT = 10
YEAR_WEIGHT = 10


def _uuid(value: Any) -> uuid.UUID:
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError) as error:
        raise ToolError(INVALID_INPUT, "reference_id wajib UUID yang sah.") from error


def _limit(value: Any) -> int:
    if value is None:
        return DEFAULT_LIMIT
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolError(INVALID_INPUT, "limit wajib bilangan bulat 1-20.")
    if value < 1 or value > MAX_LIMIT:
        raise ToolError(INVALID_INPUT, "limit wajib bilangan bulat 1-20.")
    return value


def _reason(value: Any) -> str:
    if not isinstance(value, str) or value not in ALLOWED_REASONS:
        raise ToolError(INVALID_INPUT, "reason wajib not_found atau retracted.")
    return value


async def _load_reference(session_factory: Any, reference_id: uuid.UUID) -> Reference:
    async with session_factory() as session:
        reference = await session.get(Reference, reference_id)
        if reference is None:
            raise ToolError(REFERENCE_NOT_FOUND, "Referensi tidak ditemukan.")
        return reference


def _query(reference: Reference) -> ReferenceQuery:
    return ReferenceQuery(
        raw_text=reference.raw_text,
        doi=reference.doi,
        title=reference.title,
        authors=reference.authors,
        year=reference.year,
        journal=reference.journal,
    )


def _search_text(reference: Reference) -> str:
    for value in (reference.title, reference.raw_text):
        if isinstance(value, str) and value.strip():
            return " ".join(value.split())[:300]
    raise ToolError(INVALID_INPUT, "Referensi tidak memuat teks untuk dicari.")


def _normalized_text(value: Any) -> str:
    return normalize_query(value) if isinstance(value, str) else ""


def _candidate_retracted(response: Mapping[str, Any], candidate: Mapping[str, Any]) -> bool:
    retraction = response.get("retraction")
    if isinstance(retraction, Mapping) and retraction.get("is_retracted"):
        return True
    return bool(candidate.get("is_retracted") or candidate.get("retracted"))


def _candidate(
    item: Mapping[str, Any],
    *,
    source: str,
    response: Mapping[str, Any],
    reference: ReferenceQuery,
) -> dict[str, Any] | None:
    title = item.get("title")
    if not isinstance(title, str) or not title.strip():
        return None
    if _candidate_retracted(response, item):
        return None
    doi = normalize_doi(str(item.get("doi") or "")) or None
    authors = [str(author) for author in (item.get("authors") or []) if author]
    year = item.get("year")
    journal = item.get("journal") or item.get("venue")
    candidate = {
        "source": source,
        "doi": doi,
        "title": " ".join(title.split()),
        "authors": authors,
        "year": year if isinstance(year, int) and not isinstance(year, bool) else None,
        "journal": journal if isinstance(journal, str) and journal.strip() else None,
    }
    if doi and reference.doi and doi == normalize_doi(reference.doi):
        return None
    match = metadata_match(reference, candidate)
    score = (
        TITLE_WEIGHT * float(match["title"])
        + AUTHOR_WEIGHT * float(match["authors"])
        + JOURNAL_WEIGHT * float(match["journal"])
        + (YEAR_WEIGHT if match["year_match"] else 0)
    )
    return {
        **candidate,
        "reason": CANDIDATE_REASON,
        "metadata_match_score": max(0, min(100, round(score))),
    }


def _dedupe(candidates: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Gabungkan kandidat lintas sumber; skor tertinggi menang."""
    by_key: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        key = (
            f"doi:{candidate['doi']}"
            if candidate.get("doi")
            else f"title:{_normalized_text(candidate.get('title'))}"
        )
        current = by_key.get(key)
        if current is None or candidate["metadata_match_score"] > current["metadata_match_score"]:
            by_key[key] = candidate
    return sorted(
        by_key.values(),
        key=lambda item: (-item["metadata_match_score"], _normalized_text(item.get("title"))),
    )


def _candidates_from_response(
    source: str,
    response: Mapping[str, Any],
    reference: ReferenceQuery,
) -> list[dict[str, Any]]:
    raw = response.get("candidates")
    if not isinstance(raw, list):
        return []
    return [
        candidate
        for item in raw
        if isinstance(item, Mapping)
        if (candidate := _candidate(item, source=source, response=response, reference=reference))
        is not None
    ]


def _source_error(error: BaseException) -> ToolError:
    if isinstance(error, UpstreamError):
        return ToolError(error.code, "Sumber metadata tidak dapat dihubungi.", retryable=True)
    return ToolError(INTERNAL, "Sumber metadata gagal diproses.")


async def _search_sources(
    *,
    text: str,
    reference: Reference,
    limit: int,
    crossref: CrossrefClient,
    openalex: OpenAlexClient,
) -> tuple[list[dict[str, Any]], list[str]]:
    tasks = [
        crossref.query(
            mode="search",
            title=text,
            authors=reference.authors,
            limit=limit,
        ),
        openalex.query(title=text, limit=limit),
    ]
    try:
        responses = await asyncio.wait_for(
            asyncio.gather(*tasks, return_exceptions=True),
            timeout=TOTAL_TIMEOUT_SECONDS,
        )
    except TimeoutError as error:
        raise ToolError(
            UPSTREAM_TIMEOUT,
            "Pencarian pengganti melewati batas waktu.",
            retryable=True,
        ) from error

    query = _query(reference)
    candidates: list[dict[str, Any]] = []
    errors: list[ToolError] = []
    for source, response in zip(("crossref", "openalex"), responses, strict=True):
        if isinstance(response, BaseException):
            errors.append(_source_error(response))
            continue
        if isinstance(response, Mapping):
            candidates.extend(_candidates_from_response(source, response, query))
    if not candidates and len(errors) == len(responses):
        raise errors[0]
    return candidates, ["crossref", "openalex"]


async def find_replacement(
    payload: dict[str, Any],
    *,
    session_factory: Any,
    crossref: CrossrefClient,
    openalex: OpenAlexClient,
) -> dict[str, Any]:
    """Cari pengganti untuk satu referensi; kembalikan amplop §6.0."""
    started = time.perf_counter()
    try:
        if not isinstance(payload, dict):
            raise ToolError(INVALID_INPUT, "payload wajib objek.")
        reference_id = _uuid(payload.get("reference_id"))
        _reason(payload.get("reason"))
        limit = _limit(payload.get("limit"))
        reference = await _load_reference(session_factory, reference_id)
        text = _search_text(reference)
        candidates, searched_sources = await _search_sources(
            text=text,
            reference=reference,
            limit=limit,
            crossref=crossref,
            openalex=openalex,
        )
        ranked = _dedupe(candidates)[:limit]
        return success(
            TOOL_NAME,
            {
                "candidates": ranked,
                "searched_sources": searched_sources,
                "none_found": not ranked,
            },
            started,
        )
    except ToolError as error:
        return failure(TOOL_NAME, error, started)
    except UpstreamError as error:
        return failure(
            TOOL_NAME,
            ToolError(error.code, "Sumber metadata tidak dapat dihubungi.", retryable=True),
            started,
        )
    except Exception:  # noqa: BLE001 - amplop alat tidak boleh melempar ke node
        return failure(
            TOOL_NAME,
            ToolError(UPSTREAM_UNAVAILABLE, "Pencarian pengganti gagal.", retryable=True),
            started,
        )


__all__ = ["CANDIDATE_REASON", "find_replacement"]
