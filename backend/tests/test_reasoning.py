"""Uji lapisan ReasoningProvider dan ekstraksi aturan berbasis model.

Seluruh uji tanpa jaringan: transport httpx dipalsukan dan respons dibaca dari
``fixtures/llm/``.
"""

from __future__ import annotations

import json
import logging
import socket

import httpx
import pytest
from conftest import mock_client, tape_response

from app.config import load_settings
from app.services.reasoning import (
    LLMRuleExtractionProvider,
    ReasoningProvider,
    build_reasoning_provider,
    build_rule_extraction_provider,
    check_llm_health,
)
from app.tools.envelope import ToolError


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Provider tidak boleh membuka koneksi jaringan di dalam uji."""

    def blocked_connect(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji provider tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked_connect)
    monkeypatch.setattr(socket, "create_connection", blocked_connect)


async def _no_sleep(seconds: float) -> None:
    return None


def _env(**overrides: str) -> dict[str, str]:
    values = {
        "APP_ENV": "development",
        "LLM_BASE_URL": "https://contoh.test/v1",
        "LLM_API_KEY": "kunci-uji",
        "LLM_MODEL": "model-uji",
    }
    values.update(overrides)
    return values


def _provider(client: httpx.AsyncClient | None = None) -> ReasoningProvider:
    return ReasoningProvider(
        base_url="https://contoh.test/v1",
        api_key="kunci-uji",
        model="model-uji",
        client=client,
        sleep=_no_sleep,
    )


def test_load_settings_llm_nonaktif_tanpa_kunci() -> None:
    settings = load_settings({"APP_ENV": "development"})
    assert settings.llm_enabled is False
    assert not hasattr(settings, "llm_timeout_seconds")


def test_load_settings_mengabaikan_llm_timeout_seconds_lama() -> None:
    settings = load_settings(_env(LLM_TIMEOUT_SECONDS="60"))
    assert not hasattr(settings, "llm_timeout_seconds")
    assert build_reasoning_provider(settings) is not None


def test_load_settings_llm_aktif_bila_lengkap() -> None:
    settings = load_settings(_env())
    assert settings.llm_enabled is True
    assert settings.llm_base_url == "https://contoh.test/v1"
    assert settings.llm_model == "model-uji"


def test_pabrik_provider_none_tanpa_kunci() -> None:
    settings = load_settings({"APP_ENV": "development"})
    assert build_reasoning_provider(settings) is None
    assert build_rule_extraction_provider(settings) is None


@pytest.mark.asyncio
async def test_complete_mengirim_permintaan_gaya_openai() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return tape_response("llm/chat_proposal.json")

    async with mock_client(handler) as client:
        content = await _provider(client).complete(
            [{"role": "user", "content": "Buat usulan."}],
        )

    assert content == '{"action":"set_margin","params":{"side":"left","cm":3.0}}'
    assert len(calls) == 1
    request = calls[0]
    assert request.method == "POST"
    assert str(request.url) == "https://contoh.test/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer kunci-uji"
    body = json.loads(request.content)
    assert body["model"] == "model-uji"
    assert body["messages"][0]["content"] == "Buat usulan."
    timeout = request.extensions["timeout"]
    assert timeout["connect"] == 5.0
    assert timeout["read"] is None


@pytest.mark.asyncio
async def test_complete_json_melepas_pagar_kode() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = {
            "choices": [{"message": {"role": "assistant", "content": '```json\n{"a": 1}\n```'}}]
        }
        return httpx.Response(200, json=body)

    async with mock_client(handler) as client:
        parsed = await _provider(client).complete_json("Kembalikan JSON.")

    assert parsed == {"a": 1}


@pytest.mark.asyncio
async def test_complete_gagal_transport_mengembalikan_none() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        result = await _provider(client).complete(
            [{"role": "user", "content": "Halo"}],
        )

    assert result is None


@pytest.mark.asyncio
async def test_complete_tidak_tersedia_tanpa_kunci() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={})

    provider = ReasoningProvider(
        base_url="https://contoh.test/v1",
        api_key="",
        model="model-uji",
    )
    assert provider.available is False
    assert await provider.complete([{"role": "user", "content": "Halo"}]) is None
    assert calls == []


@pytest.mark.asyncio
async def test_complete_tidak_menulis_isi_ke_log(caplog: pytest.LogCaptureFixture) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        with caplog.at_level(logging.WARNING):
            await _provider(client).complete(
                [{"role": "user", "content": "ISI-RAHASIA-PROPOSAL"}],
                caller="plan_work",
            )

    assert "ISI-RAHASIA-PROPOSAL" not in caplog.text
    assert "caller=plan_work" in caplog.text
    assert "code=UPSTREAM_TIMEOUT" in caplog.text
    assert "attempts=2" in caplog.text
    assert "duration_ms=" in caplog.text


@pytest.mark.asyncio
async def test_llm_rule_extraction_mengembalikan_baris() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return tape_response("llm/chat_extract_rules.json")

    async with mock_client(handler) as client:
        extractor = LLMRuleExtractionProvider(_provider(client))
        rows = await extractor.extract_rules("Panduan tanpa tabel.", source_name="panduan.docx")

    assert len(rows) == 1
    assert rows[0]["code"] == "MARGIN_KIRI"
    assert rows[0]["category"] == "format"


@pytest.mark.asyncio
async def test_llm_rule_extraction_gagal_mengangkat_tool_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        extractor = LLMRuleExtractionProvider(_provider(client))
        with caplog.at_level(logging.WARNING):
            with pytest.raises(ToolError) as caught:
                await extractor.extract_rules("Panduan.", source_name="panduan.docx")

    assert caught.value.code == "PARSE_FAILED"
    assert "caller=extract_rules" in caplog.text


@pytest.mark.asyncio
async def test_complete_ditolak_mencatat_pemanggil(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": {"message": "ditolak"}})

    async with mock_client(handler) as client:
        with caplog.at_level(logging.WARNING):
            result = await _provider(client).complete_json_result(
                "Kembalikan JSON.",
                caller="build_proposals",
            )

    assert result.error_code == "UPSTREAM_REJECTED"
    assert "caller=build_proposals" in caplog.text
    assert "code=UPSTREAM_REJECTED" in caplog.text
    assert "duration_ms=" in caplog.text


@pytest.mark.asyncio
async def test_llm_rule_extraction_kosong_mengembalikan_daftar_kosong() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = {"choices": [{"message": {"role": "assistant", "content": "[]"}}]}
        return httpx.Response(200, json=body)

    async with mock_client(handler) as client:
        extractor = LLMRuleExtractionProvider(_provider(client))
        rows = await extractor.extract_rules("Panduan.", source_name="panduan.docx")

    assert rows == []


def test_parse_json_content_menangani_teks_biasa() -> None:
    from app.services.reasoning import parse_json_content

    assert parse_json_content('{"ok": true}') == {"ok": True}
    assert parse_json_content("bukan json") is None
    assert parse_json_content("") is None


@pytest.mark.asyncio
async def test_complete_result_timeout_maksimal_dua_percobaan() -> None:
    calls: list[httpx.Request] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ReadTimeout("habis waktu", request=request)

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    async with mock_client(handler) as client:
        provider = ReasoningProvider(
            base_url="https://contoh.test/v1",
            api_key="kunci-uji",
            model="model-uji",
            client=client,
            sleep=fake_sleep,
        )
        result = await provider.complete_result(
            [{"role": "user", "content": "Halo"}],
        )

    assert result.text is None
    assert result.error_code == "UPSTREAM_TIMEOUT"
    assert len(calls) == 2
    assert len(sleeps) == 1
    assert 1.0 <= sleeps[0] <= 1.25


@pytest.mark.asyncio
async def test_complete_result_connect_error_gagal_cepat() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ConnectError("ditolak", request=request)

    async with mock_client(handler) as client:
        result = await _provider(client).complete_result(
            [{"role": "user", "content": "Halo"}],
        )

    assert result.error_code == "UPSTREAM_UNAVAILABLE"
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_probe_mengirim_prompt_minimal_tanpa_retry() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        body = {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        return httpx.Response(200, json=body)

    async with mock_client(handler) as client:
        provider = _provider(client)
        health = await check_llm_health(provider)

    assert health["configured"] is True
    assert health["reachable"] is True
    assert health["last_error"] is None
    assert health["checked_at"].endswith("Z")
    assert len(calls) == 1
    payload = json.loads(calls[0].content)
    assert payload["messages"] == [{"role": "user", "content": "ping"}]
    assert payload["max_tokens"] == 1
    timeout = calls[0].extensions["timeout"]
    assert timeout["connect"] <= 5.0
    assert timeout["read"] <= 5.0


@pytest.mark.asyncio
async def test_check_llm_health_melaporkan_kegagalan_tanpa_retry() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        health = await check_llm_health(_provider(client))

    assert health["configured"] is True
    assert health["reachable"] is False
    assert health["last_error"] == "UPSTREAM_TIMEOUT"
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_check_llm_health_tanpa_provider_tidak_terkonfigurasi() -> None:
    health = await check_llm_health(None)

    assert health == {
        "configured": False,
        "reachable": None,
        "last_error": None,
        "checked_at": None,
    }


@pytest.mark.asyncio
async def test_complete_tidak_menulis_kunci_api_ke_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        with caplog.at_level(logging.WARNING):
            await _provider(client).complete([{"role": "user", "content": "Halo"}])

    assert "kunci-uji" not in caplog.text
    assert "Halo" not in caplog.text
