"""Uji alat kueri luar memakai tape fixture, tanpa jaringan.

Tape yang dibaca adalah rekaman respons sintetis di ``fixtures/api``.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from conftest import mock_client, tape_handler

from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.http import UpstreamError
from app.services.openalex import OpenAlexClient
from app.tools.query_crossref import query_crossref
from app.tools.query_doaj import query_doaj
from app.tools.query_openalex import query_openalex

FIXED_NOW = datetime(2026, 12, 13, 8, 30, 0, tzinfo=UTC)


def _crossref(relative: str) -> CrossrefClient:
    return CrossrefClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler(relative)),
        clock=lambda: FIXED_NOW,
    )


def _openalex(relative: str) -> OpenAlexClient:
    return OpenAlexClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler(relative)),
    )


def _doaj(relative: str) -> DoajClient:
    return DoajClient(client=mock_client(tape_handler(relative)))


class _FailingClient:
    def __init__(self, code: str = "UPSTREAM_TIMEOUT") -> None:
        self.code = code
        self.called = False

    async def query(self, **_kwargs: Any) -> dict[str, Any]:
        self.called = True
        raise UpstreamError(self.code, "Layanan metadata tidak merespons.", retryable=True)


async def test_crossref_tool_returns_envelope_from_tape() -> None:
    client = _crossref("api/crossref/01_crossref_200.json")
    try:
        result = await query_crossref(
            client,
            {"mode": "doi", "doi": "10.1234/jmb.2021.001"},
        )
    finally:
        await client.aclose()

    assert result["ok"] is True
    assert result["tool"] == "query_crossref"
    assert result["error"] is None
    assert result["meta"]["cached"] is False
    assert result["data"]["source"] == "crossref"
    assert result["data"]["found"] is True
    assert result["data"]["candidates"][0]["doi"] == "10.1234/jmb.2021.001"


@pytest.mark.parametrize(
    "payload",
    [
        {"mode": "panggilan"},
        {"mode": "doi"},
        {"mode": "search"},
        {"mode": "search", "title": "judul", "limit": 0},
        {"mode": "search", "title": "judul", "limit": 101},
        {"mode": "search", "title": "judul", "year": True},
        {"mode": "search", "title": "judul", "force_refresh": "ya"},
    ],
)
async def test_crossref_tool_rejects_invalid_input_without_calling_client(
    payload: dict[str, Any],
) -> None:
    client = _FailingClient()

    result = await query_crossref(client, payload)

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"
    assert client.called is False


async def test_crossref_tool_maps_upstream_error() -> None:
    result = await query_crossref(
        _FailingClient("UPSTREAM_TIMEOUT"),
        {"mode": "doi", "doi": "10.1234/contoh.2021"},
    )

    assert result["ok"] is False
    assert result["data"] is None
    assert result["error"]["code"] == "UPSTREAM_TIMEOUT"
    assert result["error"]["retryable"] is True


async def test_openalex_tool_returns_envelope_from_tape() -> None:
    client = _openalex("api/openalex/04_openalex_200.json")
    try:
        result = await query_openalex(
            client,
            {"doi": "10.1234/jfk.2021.008", "limit": 5},
        )
    finally:
        await client.aclose()

    assert result["ok"] is True
    assert result["tool"] == "query_openalex"
    assert result["data"]["source"] == "openalex"
    assert result["data"]["found"] is True
    assert result["data"]["candidates"][0]["doi"] == "10.1234/jfk.2021.008"


async def test_openalex_tool_requires_doi_or_title() -> None:
    client = _FailingClient()

    result = await query_openalex(client, {"year": 2021})

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"
    assert client.called is False


async def test_openalex_tool_maps_upstream_error() -> None:
    result = await query_openalex(_FailingClient("UPSTREAM_UNAVAILABLE"), {"title": "contoh"})

    assert result["ok"] is False
    assert result["error"]["code"] == "UPSTREAM_UNAVAILABLE"


async def test_doaj_tool_returns_envelope_from_tape() -> None:
    client = _doaj("api/doaj/06_doaj_200.json")
    try:
        result = await query_doaj(
            client,
            {"title": "Perencanaan Biaya Program Pangan", "year": 2021},
        )
    finally:
        await client.aclose()

    assert result["ok"] is True
    assert result["tool"] == "query_doaj"
    assert result["data"]["source"] == "doaj"
    assert result["data"]["found"] is True
    assert result["data"]["candidates"][0]["doi"] == "10.1234/jfk.2021.008"


async def test_doaj_tool_requires_doi_or_title() -> None:
    client = _FailingClient()

    result = await query_doaj(client, {"year": 2021})

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"
    assert client.called is False


async def test_doaj_tool_maps_upstream_error() -> None:
    result = await query_doaj(_FailingClient("UPSTREAM_RATE_LIMITED"), {"doi": "10.1234/x"})

    assert result["ok"] is False
    assert result["error"]["code"] == "UPSTREAM_RATE_LIMITED"
