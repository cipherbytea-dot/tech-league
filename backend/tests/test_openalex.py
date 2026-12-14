"""Uji klien OpenAlex terhadap tape fixtures (tanpa jaringan).

Skenar: DOI ditemukan, pencarian kosong (tidak ditemukan).
"""

from __future__ import annotations

from conftest import mock_client, tape_handler

from app.services.openalex import OpenAlexClient


def _client(relative: str) -> OpenAlexClient:
    return OpenAlexClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler(relative)),
    )


async def test_doi_found_returns_metadata():
    client = _client("api/openalex/04_openalex_200.json")
    try:
        result = await client.query(doi="https://doi.org/10.1234/jfk.2021.008")
    finally:
        await client.aclose()

    assert result["source"] == "openalex"
    assert result["found"] is True
    candidate = result["candidates"][0]
    assert candidate["openalex_id"] == "W0000000001"
    assert candidate["doi"] == "10.1234/jfk.2021.008"
    assert candidate["title"] == "Perencanaan Biaya Program Pangan"
    assert candidate["authors"] == ["Budi Santoso"]
    assert candidate["year"] == 2021
    assert candidate["venue"] == "Jurnal Fiktif Kebijakan"
    assert candidate["type"] == "article"
    assert candidate["is_retracted"] is False
    assert candidate["updated_date"] is None
    assert result["meta"]["http_status"] == 200


async def test_search_empty_is_not_found():
    client = _client("api/openalex/05_openalex_200.json")
    try:
        result = await client.query(title="ketahanan pangan pesisir")
    finally:
        await client.aclose()

    assert result["found"] is False
    assert result["candidates"] == []
    assert result["meta"]["http_status"] == 200


async def test_doi_retracted_detected():
    client = _client("api/openalex/05_openalex_200_retracted.json")
    try:
        result = await client.query(doi="10.1234/ref.retracted_oa")
    finally:
        await client.aclose()

    assert result["source"] == "openalex"
    assert result["found"] is True
    candidate = result["candidates"][0]
    assert candidate["doi"] == "10.1234/ref.retracted_oa"
    assert candidate["title"] == "Artikel Ditarik oleh Penerbit via OpenAlex"
    assert candidate["year"] == 2022
    assert candidate["venue"] == "Jurnal Fiktif Terapan"
    assert candidate["type"] == "article"
    assert candidate["is_retracted"] is True
    assert result["meta"]["http_status"] == 200
