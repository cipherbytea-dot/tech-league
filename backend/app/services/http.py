"""Klien HTTP dasar untuk layanan metadata.

Semua kegagalan jaringan dipetakan ke :class:`UpstreamError` dengan kode yang
dikenal kontrak alat. Pemanggil tidak perlu menangani pengecualian httpx.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

DEFAULT_TIMEOUT_SECONDS = 8.0
DEFAULT_RETRY_DELAYS: tuple[float, ...] = (1.0, 3.0)
JITTER_RATIO = 0.25
Timeout = float | httpx.Timeout

UPSTREAM_TIMEOUT = "UPSTREAM_TIMEOUT"
UPSTREAM_RATE_LIMITED = "UPSTREAM_RATE_LIMITED"
UPSTREAM_UNAVAILABLE = "UPSTREAM_UNAVAILABLE"

RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})


@dataclass(frozen=True)
class HttpResponse:
    """Respons HTTP yang sudah dibaca dan diberi ukuran waktu."""

    status: int
    body: Any
    latency_ms: int
    retry_after: float | None = None
    attempts: int = 1


class UpstreamError(Exception):
    """Kegagalan layanan luar yang sudah dipetakan ke kode kontrak."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: bool,
        http_status: int | None = None,
        latency_ms: int | None = None,
        last_attempt_ms: int | None = None,
        retry_after: float | None = None,
        attempts: int = 0,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.http_status = http_status
        self.latency_ms = latency_ms
        self.last_attempt_ms = last_attempt_ms
        self.retry_after = retry_after
        self.attempts = attempts


async def request_json(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: Mapping[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
    timeout: Timeout = DEFAULT_TIMEOUT_SECONDS,
    retry_delays: Sequence[float] = DEFAULT_RETRY_DELAYS,
    sleep: Callable[[float], Any] | None = None,
    jitter: bool = True,
    stop_on_daily_budget: bool = False,
    fail_fast_connect: bool = False,
) -> HttpResponse:
    """Ambil JSON dengan coba ulang terbatas untuk 429 dan 5xx.

    ``Retry-After`` dihormati bila ada. Bila ``stop_on_daily_budget`` aktif dan
    badan 429 menyebut ``reason: daily_budget``, permintaan tidak dicoba ulang
    karena anggaran harian tidak pulih dalam hitungan detik.
    """
    return await _request_json(
        client,
        url,
        method="GET",
        params=params,
        headers=headers,
        json_body=None,
        timeout=timeout,
        retry_delays=retry_delays,
        sleep=sleep,
        jitter=jitter,
        stop_on_daily_budget=stop_on_daily_budget,
        fail_fast_connect=fail_fast_connect,
        service_name="Layanan metadata",
    )


async def post_json(
    client: httpx.AsyncClient,
    url: str,
    *,
    json_body: Mapping[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
    timeout: Timeout = DEFAULT_TIMEOUT_SECONDS,
    retry_delays: Sequence[float] = DEFAULT_RETRY_DELAYS,
    sleep: Callable[[float], Any] | None = None,
    jitter: bool = True,
    stop_on_daily_budget: bool = False,
    fail_fast_connect: bool = False,
    service_name: str = "Layanan metadata",
) -> HttpResponse:
    """Kirim JSON dengan aturan coba ulang yang sama seperti ``request_json``."""
    return await _request_json(
        client,
        url,
        method="POST",
        params=None,
        headers=headers,
        json_body=json_body,
        timeout=timeout,
        retry_delays=retry_delays,
        sleep=sleep,
        jitter=jitter,
        stop_on_daily_budget=stop_on_daily_budget,
        fail_fast_connect=fail_fast_connect,
        service_name=service_name,
    )


async def _request_json(
    client: httpx.AsyncClient,
    url: str,
    *,
    method: str,
    params: Mapping[str, Any] | None,
    headers: Mapping[str, str] | None,
    json_body: Mapping[str, Any] | None,
    timeout: Timeout,
    retry_delays: Sequence[float],
    sleep: Callable[[float], Any] | None,
    jitter: bool,
    stop_on_daily_budget: bool,
    fail_fast_connect: bool,
    service_name: str,
) -> HttpResponse:
    pause = sleep or _sleep
    delays = tuple(retry_delays)
    attempts_allowed = len(delays) + 1
    started = time.perf_counter()
    lower_name = service_name[:1].lower() + service_name[1:]

    for attempt in range(1, attempts_allowed + 1):
        attempt_started = time.perf_counter()
        try:
            response = await _send_request(
                client,
                method,
                url,
                params=params,
                headers=headers,
                json_body=json_body,
                timeout=timeout,
            )
        except httpx.ConnectError as error:
            if fail_fast_connect or attempt == attempts_allowed:
                raise UpstreamError(
                    UPSTREAM_UNAVAILABLE,
                    f"{service_name} tidak dapat dihubungi.",
                    retryable=True,
                    latency_ms=_elapsed_ms(started),
                    last_attempt_ms=_elapsed_ms(attempt_started),
                    attempts=attempt,
                ) from error
            await pause(_retry_delay(delays[attempt - 1], None, jitter))
            continue
        except httpx.TimeoutException as error:
            if fail_fast_connect and isinstance(error, httpx.ConnectTimeout):
                raise UpstreamError(
                    UPSTREAM_TIMEOUT,
                    f"{service_name} tidak merespons.",
                    retryable=True,
                    latency_ms=_elapsed_ms(started),
                    last_attempt_ms=_elapsed_ms(attempt_started),
                    attempts=attempt,
                ) from error
            if attempt == attempts_allowed:
                raise UpstreamError(
                    UPSTREAM_TIMEOUT,
                    f"{service_name} tidak merespons.",
                    retryable=True,
                    latency_ms=_elapsed_ms(started),
                    last_attempt_ms=_elapsed_ms(attempt_started),
                    attempts=attempt,
                ) from error
            await pause(_retry_delay(delays[attempt - 1], None, jitter))
            continue
        except httpx.HTTPError as error:
            if attempt == attempts_allowed:
                raise UpstreamError(
                    UPSTREAM_UNAVAILABLE,
                    f"{service_name} tidak dapat dihubungi.",
                    retryable=True,
                    latency_ms=_elapsed_ms(started),
                    last_attempt_ms=_elapsed_ms(attempt_started),
                    attempts=attempt,
                ) from error
            await pause(_retry_delay(delays[attempt - 1], None, jitter))
            continue

        latency_ms = _elapsed_ms(attempt_started)
        body = _json_body(response)
        retry_after = _parse_retry_after(response.headers.get("Retry-After"))

        if response.status_code < 400:
            if body is None:
                raise UpstreamError(
                    UPSTREAM_UNAVAILABLE,
                    f"Respons {lower_name} tidak dapat dibaca.",
                    retryable=True,
                    http_status=response.status_code,
                    latency_ms=_elapsed_ms(started),
                    last_attempt_ms=_elapsed_ms(attempt_started),
                    attempts=attempt,
                )
            return HttpResponse(
                status=response.status_code,
                body=body,
                latency_ms=latency_ms,
                retry_after=retry_after,
                attempts=attempt,
            )

        if response.status_code not in RETRYABLE_STATUS:
            return HttpResponse(
                status=response.status_code,
                body=body,
                latency_ms=latency_ms,
                retry_after=retry_after,
                attempts=attempt,
            )

        if response.status_code == 429 and stop_on_daily_budget and _is_daily_budget(body):
            raise UpstreamError(
                UPSTREAM_RATE_LIMITED,
                f"Anggaran harian {lower_name} habis.",
                retryable=False,
                http_status=response.status_code,
                latency_ms=_elapsed_ms(started),
                last_attempt_ms=_elapsed_ms(attempt_started),
                retry_after=retry_after,
                attempts=attempt,
            )

        if attempt == attempts_allowed:
            code = UPSTREAM_RATE_LIMITED if response.status_code == 429 else UPSTREAM_UNAVAILABLE
            message = (
                f"{service_name} membatasi permintaan."
                if response.status_code == 429
                else f"{service_name} sedang tidak tersedia."
            )
            raise UpstreamError(
                code,
                message,
                retryable=True,
                http_status=response.status_code,
                latency_ms=_elapsed_ms(started),
                last_attempt_ms=_elapsed_ms(attempt_started),
                retry_after=retry_after,
                attempts=attempt,
            )

        await pause(_retry_delay(delays[attempt - 1], retry_after, jitter))

    raise UpstreamError(
        UPSTREAM_UNAVAILABLE,
        f"{service_name} tidak dapat dihubungi.",
        retryable=True,
        latency_ms=_elapsed_ms(started),
        last_attempt_ms=_elapsed_ms(attempt_started),
        attempts=attempts_allowed,
    )


async def _send_request(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    params: Mapping[str, Any] | None,
    headers: Mapping[str, str] | None,
    json_body: Mapping[str, Any] | None,
    timeout: Timeout,
) -> httpx.Response:
    if method == "POST":
        if json_body is None:
            return await client.post(url, headers=headers, timeout=timeout)
        return await client.post(url, json=json_body, headers=headers, timeout=timeout)
    return await client.get(url, params=params, headers=headers, timeout=timeout)


async def _sleep(seconds: float) -> None:
    import asyncio

    await asyncio.sleep(seconds)


def _json_body(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return None


def _is_daily_budget(body: Any) -> bool:
    if not isinstance(body, Mapping):
        return False
    reason = body.get("reason")
    return isinstance(reason, str) and reason.casefold() == "daily_budget"


def _parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        moment = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return max(0.0, (moment - datetime.now(UTC)).total_seconds())


def _retry_delay(base: float, retry_after: float | None, jitter: bool) -> float:
    delay = base if retry_after is None else retry_after
    if not jitter:
        return delay
    return delay + random.uniform(0.0, delay * JITTER_RATIO)


def _elapsed_ms(started: float) -> int:
    return int(round((time.perf_counter() - started) * 1000))
