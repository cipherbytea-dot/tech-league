"""Klien Crossref untuk verifikasi metadata dan status penarikan.

Bentuk keluaran mengikuti ``docs/KONTRAK_API.md`` §6.7. Cache menyimpan hasil
yang ditemukan saja; DOI yang belum terdaftar tidak di-cache agar pendaftaran
baru tidak tersembunyi selama 7 hari.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote

import httpx

from app.services.cache import Cache, NullCache
from app.services.http import (
    DEFAULT_RETRY_DELAYS,
    DEFAULT_TIMEOUT_SECONDS,
    UPSTREAM_UNAVAILABLE,
    UpstreamError,
    request_json,
)

CROSSREF_BASE_URL = "https://api.crossref.org/v1"
USER_AGENT_PRODUCT = "Telisik/0.1"
DOI_CONCURRENCY = 2
SEARCH_CONCURRENCY = 1


class CrossrefClient:
    """Klien async Crossref dengan antrean terpisah dan cache TTL."""

    def __init__(
        self,
        *,
        mailto: str,
        cache: Cache | None = None,
        client: httpx.AsyncClient | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        retry_delays: Sequence[float] = DEFAULT_RETRY_DELAYS,
        sleep: Callable[[float], Any] | None = None,
        jitter: bool = True,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._mailto = mailto.strip()
        self._cache = cache or NullCache()
        self._client = client or httpx.AsyncClient()
        self._owns_client = client is None
        self._timeout = timeout
        self._retry_delays = tuple(retry_delays)
        self._sleep = sleep
        self._jitter = jitter
        self._clock = clock or _utc_now
        self._doi_queue = asyncio.Semaphore(DOI_CONCURRENCY)
        self._search_queue = asyncio.Semaphore(SEARCH_CONCURRENCY)

    async def __aenter__(self) -> CrossrefClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def query(
        self,
        *,
        mode: str,
        doi: str | None = None,
        title: str | None = None,
        authors: str | None = None,
        year: int | None = None,
        limit: int = 5,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        """Jalankan kueri DOI atau pencarian dan kembalikan data kontrak §6.7."""
        if mode == "doi":
            if not doi:
                raise ValueError("Mode doi butuh parameter doi.")
            return await self._query_doi(doi, force_refresh=force_refresh)
        if mode == "search":
            if not title:
                raise ValueError("Mode search butuh parameter title.")
            return await self._query_search(
                title=title,
                authors=authors,
                year=year,
                limit=limit,
                force_refresh=force_refresh,
            )
        raise ValueError(f"Mode Crossref tidak dikenal: {mode}")

    async def _query_doi(self, doi: str, *, force_refresh: bool) -> dict[str, Any]:
        normalized = normalize_doi(doi)
        cache_key = f"crossref:doi:{normalized}"
        cached = self._read_cache(cache_key, force_refresh=force_refresh)
        if cached is not None:
            return cached

        url = f"{CROSSREF_BASE_URL}/works/{quote(normalized, safe='/')}"
        async with self._doi_queue:
            response = await self._get(url)

        if response.status == 404:
            return self._result(
                found=False,
                candidates=[],
                message=None,
                meta=_meta(response, cached=False),
            )
        if response.status != 200:
            raise _unexpected_status("Crossref", response)

        message = _message_of(response.body)
        candidates = [_parse_candidate(message)]
        result = self._result(
            found=True,
            candidates=candidates,
            message=message,
            meta=_meta(response, cached=False),
        )
        self._cache.set(cache_key, result)
        return result

    async def _query_search(
        self,
        *,
        title: str,
        authors: str | None,
        year: int | None,
        limit: int,
        force_refresh: bool,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(int(limit), 100))
        query_text = " ".join(part for part in (title, authors) if part).strip()
        cache_key = "crossref:search:" + "|".join(
            [
                normalize_query(query_text),
                str(year or ""),
                str(safe_limit),
            ]
        )
        cached = self._read_cache(cache_key, force_refresh=force_refresh)
        if cached is not None:
            return cached

        params: dict[str, Any] = {
            "query.bibliographic": query_text,
            "rows": safe_limit,
        }
        if year:
            params["filter"] = f"from-pub-date:{year}-01-01,until-pub-date:{year}-12-31"

        async with self._search_queue:
            response = await self._get(f"{CROSSREF_BASE_URL}/works", params=params)

        if response.status == 404:
            return self._result(
                found=False,
                candidates=[],
                message=None,
                meta=_meta(response, cached=False),
            )
        if response.status != 200:
            raise _unexpected_status("Crossref", response)

        items = _items_of(response.body)[:safe_limit]
        candidates = [_parse_candidate(item) for item in items]
        result = self._result(
            found=bool(candidates),
            candidates=candidates,
            message=items,
            meta=_meta(response, cached=False),
        )
        if result["found"]:
            self._cache.set(cache_key, result)
        return result

    async def _get(
        self,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        headers = {"User-Agent": self._user_agent(), "Accept": "application/json"}
        return await request_json(
            self._client,
            url,
            params=params,
            headers=headers,
            timeout=self._timeout,
            retry_delays=self._retry_delays,
            sleep=self._sleep,
            jitter=self._jitter,
        )

    def _user_agent(self) -> str:
        if not self._mailto:
            return USER_AGENT_PRODUCT
        return f"{USER_AGENT_PRODUCT} (mailto:{self._mailto})"

    def _read_cache(self, key: str, *, force_refresh: bool) -> dict[str, Any] | None:
        if force_refresh:
            return None
        value = self._cache.get(key)
        if value is None:
            return None
        cached = dict(value)
        cached["meta"] = {**value["meta"], "cached": True}
        return cached

    def _result(
        self,
        *,
        found: bool,
        candidates: list[dict[str, Any]],
        message: Mapping[str, Any] | list[Mapping[str, Any]] | None,
        meta: dict[str, Any],
    ) -> dict[str, Any]:
        messages: list[Mapping[str, Any]] = []
        if isinstance(message, Mapping):
            messages = [message]
        elif isinstance(message, list):
            messages = message
        return {
            "source": "crossref",
            "found": found,
            "candidates": candidates,
            "retraction": _retraction(messages, self._clock),
            "meta": meta,
        }


def normalize_doi(value: str) -> str:
    """Buang awalan URL DOI dan huruf besar."""
    doi = value.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if doi.casefold().startswith(prefix):
            doi = doi[len(prefix) :]
            break
    return doi.strip().casefold()


def normalize_query(value: str) -> str:
    """Normalisasi kueri agar cache tidak peka spasi dan huruf besar."""
    return " ".join(value.casefold().split())


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _message_of(body: Any) -> Mapping[str, Any]:
    if not isinstance(body, Mapping):
        raise UpstreamError(
            UPSTREAM_UNAVAILABLE,
            "Bentuk respons Crossref tidak dikenal.",
            retryable=False,
        )
    message = body.get("message")
    if not isinstance(message, Mapping):
        raise UpstreamError(
            UPSTREAM_UNAVAILABLE,
            "Respons Crossref tidak memuat metadata karya.",
            retryable=False,
        )
    return message


def _items_of(body: Any) -> list[Mapping[str, Any]]:
    if not isinstance(body, Mapping):
        raise UpstreamError(
            UPSTREAM_UNAVAILABLE,
            "Bentuk respons Crossref tidak dikenal.",
            retryable=False,
        )
    message = body.get("message")
    if not isinstance(message, Mapping):
        return []
    items = message.get("items")
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, Mapping)]


def _parse_candidate(item: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "doi": normalize_doi(str(item.get("DOI") or "")),
        "title": _first(item.get("title")),
        "authors": [_author_name(author) for author in _list(item.get("author"))],
        "year": _year(item),
        "journal": _first(item.get("container-title")),
        "publisher": item.get("publisher"),
        "type": item.get("type"),
    }


def _author_name(author: Any) -> str:
    if not isinstance(author, Mapping):
        return ""
    family = str(author.get("family") or "").strip()
    given = str(author.get("given") or "").strip()
    if not family:
        return given
    if not given:
        return family
    initials = " ".join(f"{word[0].upper()}." for word in given.split() if word)
    return f"{family}, {initials}"


def _year(item: Mapping[str, Any]) -> int | None:
    for field in ("issued", "published", "published-print", "published-online"):
        value = item.get(field)
        if not isinstance(value, Mapping):
            continue
        parts = value.get("date-parts")
        if not isinstance(parts, list) or not parts:
            continue
        first = parts[0]
        if isinstance(first, list) and first and isinstance(first[0], int):
            return first[0]
    return None


def _first(value: Any) -> str | None:
    if isinstance(value, list) and value:
        return str(value[0])
    if isinstance(value, str):
        return value
    return None


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _retraction(
    messages: Sequence[Mapping[str, Any]],
    clock: Callable[[], datetime],
) -> dict[str, Any]:
    updated_by: list[dict[str, Any]] = []
    update_to: list[dict[str, Any]] = []
    for message in messages:
        updated_by.extend(_markers(message.get("updated-by")))
        update_to.extend(_markers(message.get("update-to")))

    notices = [
        marker
        for marker in [*updated_by, *update_to]
        if str(marker.get("type") or "").casefold() == "retraction"
    ]
    retracted = bool(notices)
    notice_doi = notices[0].get("doi") if notices else None
    return {
        "is_retracted": retracted,
        "notice_doi": notice_doi,
        "updated_by": updated_by,
        "update_to": update_to,
        "checked_at": clock().astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def _markers(value: Any) -> list[dict[str, Any]]:
    markers: list[dict[str, Any]] = []
    for item in _list(value):
        if not isinstance(item, Mapping):
            continue
        markers.append(
            {
                "type": item.get("type"),
                "doi": item.get("DOI") or item.get("doi"),
                "updated": item.get("updated"),
            }
        )
    return markers


def _meta(response: Any, *, cached: bool) -> dict[str, Any]:
    return {
        "http_status": response.status,
        "latency_ms": response.latency_ms,
        "cached": cached,
        "retry_after": response.retry_after,
    }


def _unexpected_status(source: str, response: Any) -> UpstreamError:
    return UpstreamError(
        UPSTREAM_UNAVAILABLE,
        f"{source} membalas status {response.status}.",
        retryable=False,
        http_status=response.status,
        latency_ms=response.latency_ms,
        retry_after=response.retry_after,
        attempts=response.attempts,
    )
