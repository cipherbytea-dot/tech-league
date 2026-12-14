"""Klien DOAJ untuk sumber verifikasi ketiga.

Bentuk keluaran mengikuti ``docs/KONTRAK_API.md`` §6.9. DOAJ khususnya menutup
jurnal akses terbuka Indonesia yang tidak terindeks Crossref. Cache menyimpan
hasil yang ditemukan saja, sama seperti klien lain.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any
from urllib.parse import quote

import httpx

from app.services.cache import Cache, NullCache
from app.services.crossref import normalize_doi, normalize_query
from app.services.http import (
    DEFAULT_RETRY_DELAYS,
    UPSTREAM_UNAVAILABLE,
    UpstreamError,
    request_json,
)

DOAJ_BASE_URL = "https://doaj.org/api/search/articles"
DOAJ_TIMEOUT_SECONDS = 10.0
USER_AGENT_PRODUCT = "Telisik/0.1"


class DoajClient:
    """Klien async DOAJ dengan cache TTL dan coba ulang terbatas."""

    def __init__(
        self,
        *,
        cache: Cache | None = None,
        client: httpx.AsyncClient | None = None,
        timeout: float = DOAJ_TIMEOUT_SECONDS,
        retry_delays: Sequence[float] = DEFAULT_RETRY_DELAYS,
        sleep: Callable[[float], Any] | None = None,
        jitter: bool = True,
    ) -> None:
        self._cache = cache or NullCache()
        self._client = client or httpx.AsyncClient()
        self._owns_client = client is None
        self._timeout = timeout
        self._retry_delays = tuple(retry_delays)
        self._sleep = sleep
        self._jitter = jitter

    async def __aenter__(self) -> DoajClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def query(
        self,
        *,
        doi: str | None = None,
        title: str | None = None,
        year: int | None = None,
        limit: int = 5,
    ) -> dict[str, Any]:
        """Cari artikel lewat DOI atau judul dan kembalikan data §6.9."""
        search_query = build_search_query(doi=doi, title=title, year=year)
        safe_limit = max(1, min(int(limit), 100))
        cache_key = f"doaj:{normalize_query(search_query)}|limit:{safe_limit}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            result = dict(cached)
            result["meta"] = {**cached["meta"], "cached": True}
            return result

        url = f"{DOAJ_BASE_URL}/{quote(search_query, safe='')}"
        response = await request_json(
            self._client,
            url,
            headers={"User-Agent": USER_AGENT_PRODUCT, "Accept": "application/json"},
            timeout=self._timeout,
            retry_delays=self._retry_delays,
            sleep=self._sleep,
            jitter=self._jitter,
        )

        if response.status == 404:
            return self._result(found=False, candidates=[], response=response)
        if response.status != 200:
            raise UpstreamError(
                UPSTREAM_UNAVAILABLE,
                f"DOAJ membalas status {response.status}.",
                retryable=False,
                http_status=response.status,
                latency_ms=response.latency_ms,
                retry_after=response.retry_after,
                attempts=response.attempts,
            )

        candidates = [_parse_candidate(item) for item in _results_of(response.body)[:safe_limit]]
        result = self._result(found=bool(candidates), candidates=candidates, response=response)
        if result["found"]:
            self._cache.set(cache_key, result)
        return result

    def _result(
        self,
        *,
        found: bool,
        candidates: list[dict[str, Any]],
        response: Any,
    ) -> dict[str, Any]:
        return {
            "source": "doaj",
            "found": found,
            "candidates": candidates,
            "meta": {
                "http_status": response.status,
                "latency_ms": response.latency_ms,
                "cached": False,
            },
        }


def build_search_query(
    *,
    doi: str | None,
    title: str | None,
    year: int | None,
) -> str:
    """Susun kueri pencarian DOAJ; DOI lebih diutamakan daripada judul."""
    parts: list[str] = []
    if doi:
        parts.append(f"doi:{normalize_doi(doi)}")
    elif title:
        cleaned = " ".join(title.split())
        parts.append(f'bibjson.title:"{cleaned}"')
    else:
        raise ValueError("DOAJ butuh parameter doi atau title.")
    if year:
        parts.append(f"bibjson.year:{year}")
    return " AND ".join(parts)


def _results_of(body: Any) -> list[Mapping[str, Any]]:
    if not isinstance(body, Mapping):
        raise UpstreamError(
            UPSTREAM_UNAVAILABLE,
            "Bentuk respons DOAJ tidak dikenal.",
            retryable=False,
        )
    results = body.get("results")
    if not isinstance(results, list):
        return []
    return [item for item in results if isinstance(item, Mapping)]


def _parse_candidate(item: Mapping[str, Any]) -> dict[str, Any]:
    bibjson = item.get("bibjson")
    if not isinstance(bibjson, Mapping):
        bibjson = {}
    journal = bibjson.get("journal")
    journal_title = journal.get("title") if isinstance(journal, Mapping) else None
    return {
        "doaj_id": item.get("id"),
        "doi": normalize_doi(_doi_of(bibjson)),
        "title": bibjson.get("title"),
        "authors": [_author_name(author) for author in _list(bibjson.get("author"))],
        "year": _year(bibjson.get("year")),
        "journal": journal_title,
        "license": _license_of(bibjson),
    }


def _doi_of(bibjson: Mapping[str, Any]) -> str:
    for identifier in _list(bibjson.get("identifier")):
        if not isinstance(identifier, Mapping):
            continue
        if str(identifier.get("type") or "").casefold() == "doi":
            return str(identifier.get("id") or "")
    return str(bibjson.get("doi") or "")


def _license_of(bibjson: Mapping[str, Any]) -> str | None:
    for item in _list(bibjson.get("license")):
        if isinstance(item, Mapping) and item.get("type"):
            return str(item["type"])
    return None


def _author_name(author: Any) -> str:
    if not isinstance(author, Mapping):
        return ""
    return str(author.get("name") or "").strip()


def _year(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []
