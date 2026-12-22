"""Uji adaptor alat metadata ke antarmuka klien rantai verifikasi (tanpa jaringan)."""

from __future__ import annotations

import pytest
from conftest import mock_client, tape_handler

from app.db.models import VerifiedVia
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.http import UPSTREAM_RATE_LIMITED, UPSTREAM_UNAVAILABLE, UpstreamError
from app.services.openalex import OpenAlexClient
from app.services.reference_tools import ToolSourceClient, build_source_clients


async def test_tool_source_client_membuka_data_amplop():
    async def runner(payload: dict) -> dict:
        assert payload == {"doi": "10.1234/x"}
        return {"ok": True, "data": {"found": True, "candidates": []}}

    client = ToolSourceClient("query_crossref", runner)

    result = await client.query(doi="10.1234/x")

    assert result == {"found": True, "candidates": []}


async def test_tool_source_client_memetakan_galat_amplop_ke_upstream_error():
    async def runner(_payload: dict) -> dict:
        return {
            "ok": False,
            "error": {
                "code": UPSTREAM_RATE_LIMITED,
                "message": "Batas laju.",
                "retryable": True,
            },
        }

    client = ToolSourceClient("query_openalex", runner)

    with pytest.raises(UpstreamError) as caught:
        await client.query(doi="10.1234/x")

    assert caught.value.code == UPSTREAM_RATE_LIMITED
    assert caught.value.message == "Batas laju."
    assert caught.value.retryable is True


async def test_tool_source_client_memakai_kode_bawaan_bila_galat_tidak_lengkap():
    async def runner(_payload: dict) -> dict:
        return {"ok": False, "error": None, "data": None}

    client = ToolSourceClient("query_doaj", runner)

    with pytest.raises(UpstreamError) as caught:
        await client.query(doi="10.1234/x")

    assert caught.value.code == UPSTREAM_UNAVAILABLE
    assert caught.value.retryable is False


async def test_build_source_clients_menautkan_ketiga_alat_ke_kliennya():
    crossref = CrossrefClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler("api/crossref/01_crossref_200.json")),
    )
    openalex = OpenAlexClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler("api/openalex/04_openalex_200.json")),
    )
    doaj = DoajClient(client=mock_client(tape_handler("api/doaj/06_doaj_200.json")))
    sources = build_source_clients(crossref=crossref, openalex=openalex, doaj=doaj)
    try:
        crossref_data = await sources[VerifiedVia.CROSSREF].query(
            mode="doi",
            doi="10.1234/jmb.2021.001",
        )
        openalex_data = await sources[VerifiedVia.OPENALEX].query(
            doi="https://doi.org/10.1234/jfk.2021.008",
        )
        doaj_data = await sources[VerifiedVia.DOAJ].query(
            doi="https://doi.org/10.1234/jfk.2021.008",
        )
    finally:
        await crossref.aclose()
        await openalex.aclose()
        await doaj.aclose()

    assert crossref_data["source"] == "crossref"
    assert openalex_data["source"] == "openalex"
    assert doaj_data["source"] == "doaj"
