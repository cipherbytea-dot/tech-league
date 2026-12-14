"""Uji klien DOAJ terhadap tape fixtures (tanpa jaringan)."""

from __future__ import annotations

import httpx
import pytest
from conftest import mock_client, tape_handler

from app.services.doaj import DoajClient, build_search_query
from app.services.http import UpstreamError


def _client(relative: str) -> DoajClient:
    return DoajClient(client=mock_client(tape_handler(relative)))


async def test_doi_found_parses_bibjson():
    client = _client("api/doaj/06_doaj_200.json")
    try:
        result = await client.query(doi="https://doi.org/10.1234/jfk.2021.008")
    finally:
        await client.aclose()

    assert result["source"] == "doaj"
    assert result["found"] is True
    candidate = result["candidates"][0]
    assert candidate["doaj_id"] == "0000001"
    assert candidate["doi"] == "10.1234/jfk.2021.008"
    assert candidate["title"] == "Perencanaan Biaya Program Pangan"
    assert candidate["authors"] == ["Budi Santoso"]
    assert candidate["year"] == 2021
    assert candidate["journal"] == "Jurnal Fiktif Kebijakan"
    assert result["meta"]["http_status"] == 200


async def test_empty_results_is_not_found():
    client = DoajClient(
        client=mock_client(
            lambda _request: httpx.Response(
                200,
                json={"total": 0, "page": 1, "pageSize": 0, "results": []},
            )
        )
    )
    try:
        result = await client.query(title="topik tanpa hasil")
    finally:
        await client.aclose()

    assert result["found"] is False
    assert result["candidates"] == []


async def test_unexpected_status_raises_upstream_error():
    client = DoajClient(client=mock_client(lambda _request: httpx.Response(500, json={})))
    try:
        with pytest.raises(UpstreamError) as caught:
            await client.query(doi="10.1234/gagal.2021.001")
    finally:
        await client.aclose()

    assert caught.value.code == "UPSTREAM_UNAVAILABLE"


def test_search_query_uses_doi_first_and_year_filter():
    query = build_search_query(doi="https://doi.org/10.1234/a.2021.001", title=None, year=2021)
    assert query == "doi:10.1234/a.2021.001 AND bibjson.year:2021"

    title_query = build_search_query(doi=None, title="  Pangan   Pesisir ", year=None)
    assert title_query == 'bibjson.title:"Pangan Pesisir"'


def test_search_query_requires_identifier():
    with pytest.raises(ValueError):
        build_search_query(doi=None, title=None, year=2020)
