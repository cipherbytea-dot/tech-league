"""Uji klien HTTP dasar: coba ulang, Retry-After, timeout, anggaran harian."""

from __future__ import annotations

import json

import httpx
import pytest
from conftest import mock_client

from app.services.http import (
    UPSTREAM_RATE_LIMITED,
    UPSTREAM_TIMEOUT,
    UPSTREAM_UNAVAILABLE,
    UpstreamError,
    post_json,
    request_json,
)


async def test_retries_rate_limit_then_succeeds():
    calls: list[httpx.Request] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) < 3:
            return httpx.Response(429, json={"status": "error"})
        return httpx.Response(200, json={"status": "ok"})

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    async with mock_client(handler) as client:
        result = await request_json(
            client,
            "https://contoh.test/works",
            sleep=fake_sleep,
            jitter=False,
        )

    assert result.status == 200
    assert result.attempts == 3
    assert len(calls) == 3
    assert sleeps == [1.0, 3.0]


async def test_honors_retry_after_header():
    calls: list[httpx.Request] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "2"}, json={})
        return httpx.Response(200, json={"status": "ok"})

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    async with mock_client(handler) as client:
        await request_json(
            client,
            "https://contoh.test/works",
            sleep=fake_sleep,
            jitter=False,
        )

    assert sleeps == [2.0]


async def test_timeout_raises_typed_error_after_retries():
    calls: list[httpx.Request] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ReadTimeout("habis waktu", request=request)

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    async with mock_client(handler) as client:
        with pytest.raises(UpstreamError) as caught:
            await request_json(
                client,
                "https://contoh.test/works",
                sleep=fake_sleep,
                jitter=False,
            )

    assert caught.value.code == UPSTREAM_TIMEOUT
    assert caught.value.retryable is True
    assert len(calls) == 3
    assert sleeps == [1.0, 3.0]


async def test_daily_budget_is_not_retried():
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(429, json={"reason": "daily_budget"})

    async with mock_client(handler) as client:
        with pytest.raises(UpstreamError) as caught:
            await request_json(
                client,
                "https://contoh.test/works",
                stop_on_daily_budget=True,
                sleep=_no_sleep,
                jitter=False,
            )

    assert caught.value.code == UPSTREAM_RATE_LIMITED
    assert caught.value.retryable is False
    assert len(calls) == 1


async def test_client_error_is_returned_without_retry():
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(404, json={"status": "error"})

    async with mock_client(handler) as client:
        result = await request_json(
            client,
            "https://contoh.test/works",
            sleep=_no_sleep,
            jitter=False,
        )

    assert result.status == 404
    assert len(calls) == 1


async def test_post_json_mengirim_badan_dan_retry_429() -> None:
    calls: list[httpx.Request] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(429, json={"status": "error"})
        return httpx.Response(200, json={"choices": []})

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    async with mock_client(handler) as client:
        result = await post_json(
            client,
            "https://contoh.test/v1/chat/completions",
            json_body={"model": "uji"},
            headers={"Authorization": "Bearer kunci"},
            sleep=fake_sleep,
            jitter=False,
        )

    assert result.status == 200
    assert result.attempts == 2
    assert sleeps == [1.0]
    assert calls[0].method == "POST"
    assert json.loads(calls[0].content) == {"model": "uji"}
    assert calls[0].headers["authorization"] == "Bearer kunci"


async def test_post_json_timeout_memakai_nama_layanan() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        with pytest.raises(UpstreamError) as caught:
            await post_json(
                client,
                "https://contoh.test/v1/chat/completions",
                json_body={},
                service_name="Layanan model AI",
                sleep=_no_sleep,
                jitter=False,
            )

    assert caught.value.code == UPSTREAM_TIMEOUT
    assert "Layanan model AI" in caught.value.message


async def _no_sleep(seconds: float) -> None:
    return None


async def test_post_json_meneruskan_timeout_koneksi_dan_baca() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"status": "ok"})

    async with mock_client(handler) as client:
        await post_json(
            client,
            "https://contoh.test/v1/chat/completions",
            json_body={"model": "uji"},
            timeout=httpx.Timeout(60.0, connect=5.0),
            sleep=_no_sleep,
        )

    assert len(requests) == 1
    timeout = requests[0].extensions["timeout"]
    assert timeout["connect"] == 5.0
    assert timeout["read"] == 60.0


async def test_read_timeout_model_maksimal_dua_percobaan() -> None:
    calls: list[httpx.Request] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ReadTimeout("habis waktu", request=request)

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    async with mock_client(handler) as client:
        with pytest.raises(UpstreamError) as caught:
            await post_json(
                client,
                "https://contoh.test/v1/chat/completions",
                json_body={},
                retry_delays=(1.0,),
                fail_fast_connect=True,
                sleep=fake_sleep,
                jitter=False,
            )

    assert caught.value.code == UPSTREAM_TIMEOUT
    assert len(calls) == 2
    assert sleeps == [1.0]


async def test_connect_error_dengan_fail_fast_tanpa_retry() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ConnectError("ditolak", request=request)

    async with mock_client(handler) as client:
        with pytest.raises(UpstreamError) as caught:
            await post_json(
                client,
                "https://contoh.test/v1/chat/completions",
                json_body={},
                retry_delays=(1.0,),
                fail_fast_connect=True,
                sleep=_no_sleep,
                jitter=False,
            )

    assert caught.value.code == UPSTREAM_UNAVAILABLE
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_error_menyimpan_durasi_percobaan_terakhir(monkeypatch):
    import app.services.http as http_module

    class FakeTime:
        def __init__(self) -> None:
            self._seconds = 0.0

        def perf_counter(self) -> float:
            current = self._seconds
            self._seconds += 1.0
            return current

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async def fake_sleep(seconds: float) -> None:
        return None

    monkeypatch.setattr(http_module, "time", FakeTime())
    async with mock_client(handler) as client:
        with pytest.raises(UpstreamError) as caught:
            await post_json(
                client,
                "https://contoh.test/v1/chat/completions",
                json_body={"model": "uji"},
                retry_delays=(1.0,),
                sleep=fake_sleep,
                jitter=False,
                service_name="Layanan model AI",
            )

    assert caught.value.attempts == 2
    assert caught.value.latency_ms == 3000
    assert caught.value.last_attempt_ms == 2000
