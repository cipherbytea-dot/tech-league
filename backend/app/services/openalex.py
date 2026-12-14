"""Klien OpenAlex untuk metadata dan status penarikan.

Bentuk keluaran mengikuti ``docs/KONTRAK_API.md`` §6.8. Kunci API bersifat
opsional: tanpa kunci, ``mailto`` tetap dikirim dan kuota anonim berlaku.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

import httpx

from app.services.cache import Cache, NullCache
from app.services.crossref import normalize_doi, normalize_query
from app.services.http import (
    DEFAULT_RETRY_DELAYS,
    DEFAULT_TIMEOUT_SECONDS,
    UPSTREAM_UNAVAILABLE,
    UpstreamError,
    request_json,
)

OPENALEX_BASE_URL = "https://api.openalex.org/works"
USER_AGENT_PRODUCT = "Telisik/0.1"


class OpenAlexClient:
    """Klien async OpenAlex dengan cache TTL dan dukungan kunci opsional."""

    def __init__(
        self,
        *,
        mailto: str,
        api_key: str | None = None,
        cache: Cache | None = None,
        client: httpx.AsyncClient | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        retry_delays: Sequence[float] = DEFAULT_RETRY_DELAYS,
        sleep: Callable[[float], Any] | None = None,
        jitter: bool = True,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._mailto = mailto.strip()
        self._api_key = (api_key or "").strip()
        self._cache = cache or NullCache()
        self._client = client or httpx.AsyncClient()
        self._owns_client = client is None
        self._timeout = timeout
        self._retry_delays = tuple(retry_delays)
        self._sleep = sleep
        self._jitter = jitter
        self._clock = clock or _utc_now

    async def __aenter__(self) -> OpenAlexClient:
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
        """Cari karya berdasarkan DOI atau judul dan kembalikan data §6.8."""
        if not doi and not title:
            raise ValueError("OpenAlex butuh parameter doi atau title.")

        safe_limit = max(1, min(int(limit), 100))
        cache_key = "openalex:" + "|".join(
            [
                f"doi:{normalize_doi(doi)}" if doi else "",
                f"title:{normalize_query(title or '')}",
                f"year:{year or ''}",
                f"limit:{safe_limit}",
            ]
        )
        cached = self._cache.get(cache_key)
        if cached is not None:
            result = dict(cached)
            result["meta"] = {**cached["meta"], "cached": True}
            return result

        params: dict[str, Any] = {"per-page": safe_limit}
        filters: list[str] = []
        if doi:
            filters.append(f"doi:{normalize_doi(doi)}")
        if year:
            filters.append(f"publication_year:{year}")
        if filters:
            params["filter"] = ",".join(filters)
        if title and not doi:
            params["search"] = title
        if self._mailto:
            params["mailto"] = self._mailto
        if self._api_key:
            params["api_key"] = self._api_key

        response = await request_json(
            self._client,
            OPENALEX_BASE_URL,
            params=params,
            headers={
                "User-Agent": self._user_agent(),
                "Accept": "application/json",
            },
            timeout=self._timeout,
            retry_delays=self._retry_delays,
            sleep=self._sleep,
            jitter=self._jitter,
            stop_on_daily_budget=True,
        )

        if response.status == 404:
            return self._result(
                found=False,
                candidates=[],
                response=response,
                cached=False,
            )
        if response.status != 200:
            raise UpstreamError(
                UPSTREAM_UNAVAILABLE,
                f"OpenAlex membalas status {response.status}.",
                retryable=False,
                http_status=response.status,
                latency_ms=response.latency_ms,
                retry_after=response.retry_after,
                attempts=response.attempts,
            )

        candidates = [_parse_candidate(item) for item in _results_of(response.body)[:safe_limit]]
        result = self._result(
            found=bool(candidates),
            candidates=candidates,
            response=response,
            cached=False,
        )
        if result["found"]:
            self._cache.set(cache_key, result)
        return result

    def _user_agent(self) -> str:
        if not self._mailto:
            return USER_AGENT_PRODUCT
        return f"{USER_AGENT_PRODUCT} (mailto:{self._mailto})"

    def _result(
        self,
        *,
        found: bool,
        candidates: list[dict[str, Any]],
        response: Any,
        cached: bool,
    ) -> dict[str, Any]:
        return {
            "source": "openalex",
            "found": found,
            "candidates": candidates,
            "meta": {
                "http_status": response.status,
                "latency_ms": response.latency_ms,
                "cached": cached,
            },
        }


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _results_of(body: Any) -> list[Mapping[str, Any]]:
    if not isinstance(body, Mapping):
        raise UpstreamError(
            UPSTREAM_UNAVAILABLE,
            "Bentuk respons OpenAlex tidak dikenal.",
            retryable=False,
        )
    results = body.get("results")
    if not isinstance(results, list):
        return []
    return [item for item in results if isinstance(item, Mapping)]


def _parse_candidate(item: Mapping[str, Any]) -> dict[str, Any]:
    source = item.get("primary_location")
    venue = None
    if isinstance(source, Mapping):
        primary = source.get("source")
        if isinstance(primary, Mapping):
            venue = primary.get("display_name")

    authors = []
    for authorship in item.get("authorships") or []:
        if not isinstance(authorship, Mapping):
            continue
        author = authorship.get("author")
        if isinstance(author, Mapping) and author.get("display_name"):
            authors.append(str(author["display_name"]))

    return {
        "openalex_id": _openalex_id(item.get("id")),
        "doi": normalize_doi(str(item.get("doi") or "")),
        "title": item.get("title"),
        "authors": authors,
        "year": item.get("publication_year"),
        "venue": venue,
        "type": item.get("type"),
        "is_retracted": bool(item.get("is_retracted", False)),
        "updated_date": item.get("updated_date"),
    }


def _openalex_id(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    return value.rstrip("/").rsplit("/", 1)[-1]
