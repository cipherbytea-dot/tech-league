"""Uji alat `query_crossref`/`query_openalex`/`query_doaj` dan builder klien.

Seluruh uji tanpa jaringan: klien memakai transport palsu/tape fixtures.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from conftest import mock_client, tape_handler, test_settings

from app.services import monitoring
from app.services.cache import CompositeCache, MemoryCache
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.http import UPSTREAM_UNAVAILABLE, UpstreamError
from app.services.openalex import OpenAlexClient
from app.tools.query_crossref import query_crossref
from app.tools.query_doaj import query_doaj
from app.tools.query_openalex import query_openalex


async def test_build_metadata_clients_merangkai_setting_tanpa_jaringan(tmp_path):
    settings = replace(
        test_settings("sqlite+aiosqlite:///:memory:"),
        crossref_mailto="crossref@telisik.test",
        openalex_mailto="openalex@telisik.test",
        openalex_api_key="kunci-uji-palsu",
        metadata_cache_dir=str(tmp_path),
    )
    crossref, openalex, doaj = monitoring.build_metadata_clients(settings)
    try:
        assert isinstance(crossref, CrossrefClient)
        assert isinstance(openalex, OpenAlexClient)
        assert isinstance(doaj, DoajClient)
        assert crossref._mailto == "crossref@telisik.test"
        assert openalex._mailto == "openalex@telisik.test"
        assert openalex._api_key == "kunci-uji-palsu"
        assert isinstance(openalex._cache, CompositeCache)
        assert isinstance(doaj._cache, CompositeCache)
    finally:
        await crossref.aclose()
        await openalex.aclose()
        await doaj.aclose()


async def test_build_metadata_clients_tanpa_cache_dir_memakai_cache_memori():
    settings = replace(
        test_settings("sqlite+aiosqlite:///:memory:"),
        metadata_cache_dir="",
    )
    _, openalex, doaj = monitoring.build_metadata_clients(settings)
    try:
        assert isinstance(openalex._cache, MemoryCache)
        assert isinstance(doaj._cache, MemoryCache)
    finally:
        await openalex.aclose()
        await doaj.aclose()


async def test_query_crossref_mengembalikan_amplop_data_doi_ditemukan():
    client = CrossrefClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler("api/crossref/01_crossref_200.json")),
    )
    try:
        envelope = await query_crossref(
            {
                "mode": "doi",
                "doi": "10.1234/jmb.2021.001",
                "penanda_asing": "diabaikan",
            },
            client=client,
        )
    finally:
        await client.aclose()

    assert envelope["ok"] is True
    assert envelope["tool"] == "query_crossref"
    assert envelope["error"] is None
    assert envelope["data"]["source"] == "crossref"
    assert envelope["data"]["found"] is True
    assert envelope["data"]["candidates"][0]["doi"] == "10.1234/jmb.2021.001"
    assert envelope["meta"]["duration_ms"] >= 0


async def test_query_crossref_mode_hilang_mengembalikan_invalid_input():
    client = CrossrefClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler("api/crossref/01_crossref_200.json")),
    )
    try:
        envelope = await query_crossref({"doi": "10.1234/jmb.2021.001"}, client=client)
    finally:
        await client.aclose()

    assert envelope["ok"] is False
    assert envelope["error"]["code"] == "INVALID_INPUT"


async def test_query_crossref_gangguan_upstream_dipetakan_ke_kode_kontrak():
    class FailingClient:
        async def query(self, **_: Any) -> dict[str, Any]:
            raise UpstreamError(
                UPSTREAM_UNAVAILABLE,
                "Crossref tidak terjangkau.",
                retryable=True,
            )

    envelope = await query_crossref(
        {"mode": "doi", "doi": "10.1234/jmb.2021.001"},
        client=FailingClient(),  # type: ignore[arg-type]
    )

    assert envelope["ok"] is False
    assert envelope["error"]["code"] == UPSTREAM_UNAVAILABLE
    assert envelope["error"]["retryable"] is True


async def test_query_openalex_mengembalikan_amplop_data_doi_ditemukan():
    client = OpenAlexClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler("api/openalex/04_openalex_200.json")),
    )
    try:
        envelope = await query_openalex(
            {"doi": "https://doi.org/10.1234/jfk.2021.008"},
            client=client,
        )
    finally:
        await client.aclose()

    assert envelope["ok"] is True
    assert envelope["tool"] == "query_openalex"
    assert envelope["data"]["source"] == "openalex"
    assert envelope["data"]["candidates"][0]["openalex_id"] == "W0000000001"


async def test_query_openalex_tanpa_doi_atau_judul_invalid_input():
    client = OpenAlexClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler("api/openalex/04_openalex_200.json")),
    )
    try:
        envelope = await query_openalex({"year": 2021}, client=client)
    finally:
        await client.aclose()

    assert envelope["ok"] is False
    assert envelope["error"]["code"] == "INVALID_INPUT"


async def test_query_doaj_mengembalikan_amplop_data_doi_ditemukan():
    client = DoajClient(
        client=mock_client(tape_handler("api/doaj/06_doaj_200.json")),
    )
    try:
        envelope = await query_doaj(
            {"doi": "https://doi.org/10.1234/jfk.2021.008"},
            client=client,
        )
    finally:
        await client.aclose()

    assert envelope["ok"] is True
    assert envelope["tool"] == "query_doaj"
    assert envelope["data"]["source"] == "doaj"
    assert envelope["data"]["candidates"][0]["doaj_id"] == "0000001"


@pytest.mark.parametrize("payload", [None, [], "teks"])
async def test_query_doaj_payload_bukan_objek_invalid_input(payload: Any):
    client = DoajClient(client=mock_client(tape_handler("api/doaj/06_doaj_200.json")))
    try:
        envelope = await query_doaj(payload, client=client)
    finally:
        await client.aclose()

    assert envelope["ok"] is False
    assert envelope["error"]["code"] == "INVALID_INPUT"
