"""Uji klien Crossref terhadap tape fixtures (tanpa jaringan).

Skenar: DOI ditemukan, DOI ditarik, DOI tidak ditemukan, pencarian
ditemukan, dan normalisasi awalan DOI / huruf besar.
"""

from __future__ import annotations

from datetime import UTC, datetime

from conftest import mock_client, tape_handler

from app.services.crossref import CrossrefClient

FIXED_NOW = datetime(2026, 12, 13, 8, 30, 0, tzinfo=UTC)


def _client(relative: str) -> CrossrefClient:
    return CrossrefClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler(relative)),
        clock=lambda: FIXED_NOW,
    )


async def test_doi_found_returns_metadata():
    client = _client("api/crossref/01_crossref_200.json")
    try:
        result = await client.query(mode="doi", doi="10.1234/jmb.2021.001")
    finally:
        await client.aclose()

    assert result["source"] == "crossref"
    assert result["found"] is True
    candidate = result["candidates"][0]
    assert candidate["doi"] == "10.1234/jmb.2021.001"
    assert candidate["title"] == "Pola Pengeluaran Rumah Tangga Pesisir"
    assert candidate["authors"] == ["Rahmawati, S."]
    assert candidate["year"] == 2020
    assert candidate["journal"] == "Jurnal Fiktif Ekonomi"
    assert candidate["publisher"] == "Penerbit Fiktif"
    assert result["retraction"]["is_retracted"] is False
    assert result["retraction"]["notice_doi"] is None
    assert result["meta"]["http_status"] == 200
    assert result["meta"]["cached"] is False


async def test_doi_retracted_detected():
    client = _client("api/crossref/02_crossref_200.json")
    try:
        result = await client.query(mode="doi", doi="10.5678/jtp.2020.014")
    finally:
        await client.aclose()

    assert result["found"] is True
    assert result["retraction"]["is_retracted"] is True
    assert result["retraction"]["notice_doi"] == "10.5678/jtp.2020.014.retraction"
    assert len(result["retraction"]["updated_by"]) == 1
    assert result["retraction"]["updated_by"][0]["type"] == "retraction"


async def test_doi_not_found():
    client = _client("api/crossref/03_crossref_404.json")
    try:
        result = await client.query(mode="doi", doi="10.9999/tidak.ada")
    finally:
        await client.aclose()

    assert result["found"] is False
    assert result["candidates"] == []
    assert result["meta"]["http_status"] == 404


async def test_search_found():
    client = _client("api/crossref/06_crossref_search_200.json")
    try:
        result = await client.query(mode="search", title="ketahanan pangan pesisir", limit=5)
    finally:
        await client.aclose()

    assert result["found"] is True
    assert result["candidates"][0]["doi"] == "10.1234/jfk.2021.008"
    assert result["candidates"][0]["year"] == 2021


async def test_doi_normalizes_prefix_and_case():
    client = _client("api/crossref/01_crossref_200.json")
    try:
        result = await client.query(mode="doi", doi="https://doi.org/10.1234/JMB.2021.001")
    finally:
        await client.aclose()

    assert result["found"] is True
    assert result["candidates"][0]["doi"] == "10.1234/jmb.2021.001"


async def test_doi_retracted_via_update_to():
    client = _client("api/crossref/07_crossref_200_update_to_retraction.json")
    try:
        result = await client.query(mode="doi", doi="10.1234/ref.update_to")
    finally:
        await client.aclose()

    assert result["found"] is True
    assert result["retraction"]["is_retracted"] is True
    assert result["retraction"]["notice_doi"] == "10.1234/ref.update_to.retraction"
    assert len(result["retraction"]["update_to"]) == 1
    assert result["retraction"]["update_to"][0]["type"] == "retraction"
    assert len(result["retraction"]["updated_by"]) == 0
