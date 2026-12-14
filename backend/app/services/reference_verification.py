"""Rantai verifikasi referensi tiga sumber: Crossref → OpenAlex → DOAJ.

Rantai berjalan deterministik setelah klien disuntik: tidak ada jaringan di
dalam logika keputusan. Setiap percobaan dicatat untuk layar audit, dan sumber
yang gagal tidak menghentikan pencarian sumber berikutnya. Status hanya tiga:
``verified``, ``review``, ``problem``. Tidak ditemukan tidak pernah berarti
palsu (``docs/KONTRAK_API.md`` §3).
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from rapidfuzz import fuzz

from app.db.models import ReferenceStatus, VerifiedVia
from app.services.crossref import normalize_doi, normalize_query
from app.services.http import UpstreamError

TITLE_THRESHOLD = 0.90
AUTHORS_THRESHOLD = 0.80
JOURNAL_THRESHOLD = 0.80
DEFAULT_SOURCES: tuple[VerifiedVia, ...] = (
    VerifiedVia.CROSSREF,
    VerifiedVia.OPENALEX,
    VerifiedVia.DOAJ,
)
RETRACTION_NOTE = "Ditarik oleh penerbit."
_WORD_PATTERN = re.compile(r"[^\w\s]+")


class MetadataClient(Protocol):
    """Antarmuka minimal klien metadata yang dipakai rantai verifikasi."""

    async def query(self, **kwargs: Any) -> dict[str, Any]: ...


@dataclass(frozen=True)
class ReferenceQuery:
    """Satu entri pustaka yang akan diverifikasi."""

    raw_text: str
    doi: str | None = None
    title: str | None = None
    authors: str | None = None
    year: int | None = None
    journal: str | None = None


@dataclass(frozen=True)
class Attempt:
    """Satu percobaan sumber, disimpan ke ``verification_attempts``."""

    source: VerifiedVia
    query: str
    found: bool
    http_status: int | None = None
    latency_ms: int | None = None
    error_code: str | None = None
    response_excerpt: dict[str, Any] | None = None


@dataclass(frozen=True)
class VerificationOutcome:
    """Hasil akhir rantai untuk satu referensi."""

    status: ReferenceStatus
    attempts: tuple[Attempt, ...]
    verified_via: VerifiedVia | None = None
    metadata_match: dict[str, Any] | None = None
    retraction_note: str | None = None
    candidate: dict[str, Any] | None = field(default=None, compare=False)


async def verify_reference(
    reference: ReferenceQuery,
    *,
    crossref: MetadataClient,
    openalex: MetadataClient,
    doaj: MetadataClient,
    sources: Sequence[VerifiedVia] = DEFAULT_SOURCES,
) -> VerificationOutcome:
    """Jalankan rantai fallback dan putuskan status referensi."""
    clients = {
        VerifiedVia.CROSSREF: crossref,
        VerifiedVia.OPENALEX: openalex,
        VerifiedVia.DOAJ: doaj,
    }
    attempts: list[Attempt] = []
    last_match: dict[str, Any] | None = None

    for source in sources:
        request = _request_for(source, reference)
        if request is None:
            continue
        kwargs, label = request
        attempt, candidate, note = await _attempt_source(
            source, clients[source], kwargs, label, reference
        )
        attempts.append(attempt)
        if candidate is None:
            continue
        match = metadata_match(reference, candidate)
        last_match = match
        if note:
            return _outcome(
                ReferenceStatus.PROBLEM,
                attempts,
                source=source,
                match=match,
                note=note,
                candidate=candidate,
            )
        if _match_is_verified(match):
            return _outcome(
                ReferenceStatus.VERIFIED,
                attempts,
                source=source,
                match=match,
                candidate=candidate,
            )
        if reference.doi:
            break

    return _outcome(
        ReferenceStatus.REVIEW,
        attempts,
        match=last_match,
        candidate=None,
    )


async def _attempt_source(
    source: VerifiedVia,
    client: MetadataClient,
    kwargs: dict[str, Any],
    label: str,
    reference: ReferenceQuery,
) -> tuple[Attempt, dict[str, Any] | None, str | None]:
    """Panggil satu sumber dan ubah galat menjadi percobaan gagal."""
    try:
        response = await client.query(**kwargs)
    except UpstreamError as error:
        return (
            Attempt(
                source=source,
                query=label,
                found=False,
                http_status=error.http_status,
                latency_ms=error.latency_ms,
                error_code=error.code,
            ),
            None,
            None,
        )
    candidate = _best_candidate(reference, response)
    meta = response.get("meta") or {}
    retracted = _is_retracted(response, candidate)
    attempt = Attempt(
        source=source,
        query=label,
        found=bool(response.get("found")),
        http_status=meta.get("http_status"),
        latency_ms=meta.get("latency_ms"),
        response_excerpt={
            "found": bool(response.get("found")),
            "candidate_count": len(response.get("candidates") or []),
            "doi": candidate.get("doi") if candidate else None,
            "retracted": retracted,
        },
    )
    note = _retraction_note(response, candidate) if retracted else None
    return attempt, candidate, note


def _request_for(
    source: VerifiedVia,
    reference: ReferenceQuery,
) -> tuple[dict[str, Any], str] | None:
    """Parameter kueri per sumber; ``None`` bila medan kunci tidak tersedia."""
    doi = normalize_doi(reference.doi) if reference.doi else None
    title = reference.title.strip() if reference.title else None
    if source is VerifiedVia.CROSSREF:
        if doi:
            return {"mode": "doi", "doi": doi}, doi
        if title:
            return (
                {
                    "mode": "search",
                    "title": title,
                    "authors": reference.authors,
                    "year": reference.year,
                },
                title,
            )
        return None
    if not doi and not title:
        return None
    return {"doi": doi, "title": title, "year": reference.year}, doi or title or ""


def _best_candidate(
    reference: ReferenceQuery,
    response: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Pilih kandidat dengan skor kecocokan tertinggi, bukan yang pertama."""
    candidates = response.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        return None
    normalized = [_normalize_candidate(item) for item in candidates if isinstance(item, Mapping)]
    usable = [item for item in normalized if item is not None]
    if not usable:
        return None
    return max(usable, key=lambda item: _candidate_rank(reference, item))


def _candidate_rank(reference: ReferenceQuery, candidate: dict[str, Any]) -> tuple[float, bool]:
    match = metadata_match(reference, candidate)
    score = float(match["title"]) + float(match["authors"]) + float(match["journal"])
    return score, bool(match["year_match"])


def _normalize_candidate(item: Mapping[str, Any]) -> dict[str, Any] | None:
    title = item.get("title")
    if not isinstance(title, str) or not title.strip():
        return None
    journal = item.get("journal") or item.get("venue")
    retracted = item.get("is_retracted")
    return {
        "source": item.get("source"),
        "doi": item.get("doi"),
        "title": title,
        "authors": [str(author) for author in (item.get("authors") or []) if author],
        "year": item.get("year") if isinstance(item.get("year"), int) else None,
        "journal": journal if isinstance(journal, str) else None,
        "retracted": bool(retracted),
    }


def metadata_match(reference: ReferenceQuery, candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Skor per medan 0–1 dan kecocokan tahun sesuai kontrak §5.8."""
    title = _score(reference.title, candidate.get("title"))
    authors = _author_score(reference.authors, candidate.get("authors") or [])
    journal = _score(reference.journal, candidate.get("journal"))
    year_match = reference.year is not None and reference.year == candidate.get("year")
    return {
        "title": title,
        "authors": authors,
        "journal": journal,
        "year_match": year_match,
    }


def _match_is_verified(match: Mapping[str, Any]) -> bool:
    return (
        float(match.get("title") or 0.0) >= TITLE_THRESHOLD
        and float(match.get("authors") or 0.0) >= AUTHORS_THRESHOLD
        and float(match.get("journal") or 0.0) >= JOURNAL_THRESHOLD
        and bool(match.get("year_match"))
    )


def _score(left: Any, right: Any) -> float:
    if not isinstance(left, str) or not isinstance(right, str):
        return 0.0
    if not left.strip() or not right.strip():
        return 0.0
    return round(fuzz.token_set_ratio(_normalize_text(left), _normalize_text(right)) / 100, 3)


def _author_score(query_authors: Any, candidate_authors: Sequence[Any]) -> float:
    """Cocokkan nama keluarga kandidat dengan kata pada penulis yang ditulis."""
    if not isinstance(query_authors, str) or not query_authors.strip():
        return 0.0
    query_words = set(_normalize_text(query_authors).split())
    surnames = [surname for name in candidate_authors if (surname := _surname(str(name)))]
    if not surnames:
        return 0.0
    matched = sum(1 for surname in surnames if surname in query_words)
    return round(matched / len(surnames), 3)


def _surname(name: str) -> str:
    """Ambil nama keluarga; format ``Keluarga, Inisial`` didahulukan."""
    if "," in name:
        family = _normalize_text(name.split(",", 1)[0])
        return family.split()[-1] if family else ""
    words = _normalize_text(name).split()
    return words[-1] if words else ""


def _normalize_text(value: str) -> str:
    cleaned = _WORD_PATTERN.sub(" ", value.casefold())
    return " ".join(cleaned.split())


def _is_retracted(
    response: Mapping[str, Any],
    candidate: Mapping[str, Any] | None,
) -> bool:
    retraction = response.get("retraction")
    if isinstance(retraction, Mapping) and retraction.get("is_retracted"):
        return True
    return bool(candidate and candidate.get("retracted"))


def _retraction_note(
    response: Mapping[str, Any],
    candidate: Mapping[str, Any] | None,
) -> str | None:
    retraction = response.get("retraction")
    if isinstance(retraction, Mapping) and retraction.get("is_retracted"):
        notice = retraction.get("notice_doi")
        return f"{RETRACTION_NOTE} Pemberitahuan: {notice}." if notice else RETRACTION_NOTE
    if candidate and candidate.get("retracted"):
        return RETRACTION_NOTE
    return None


def _outcome(
    status: ReferenceStatus,
    attempts: list[Attempt],
    *,
    source: VerifiedVia | None = None,
    match: dict[str, Any] | None = None,
    note: str | None = None,
    candidate: dict[str, Any] | None = None,
) -> VerificationOutcome:
    return VerificationOutcome(
        status=status,
        attempts=tuple(attempts),
        verified_via=source,
        metadata_match=match,
        retraction_note=note,
        candidate=candidate,
    )


def raw_text_hash(raw_text: str) -> str:
    """Hash teks ternormalisasi untuk dedupe referensi tanpa DOI."""
    return hashlib.sha256(normalize_query(raw_text).encode("utf-8")).hexdigest()
