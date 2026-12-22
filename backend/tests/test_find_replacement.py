"""Uji alat ``find_replacement`` dengan rekaman respons sintetis, tanpa jaringan."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
from conftest import mock_client, tape_response

from app.db.models import Reference, ReferenceStatus
from app.services.crossref import CrossrefClient
from app.services.openalex import OpenAlexClient
from app.tools.envelope import INVALID_INPUT, REFERENCE_NOT_FOUND
from app.tools.find_replacement import find_replacement


async def _seed_reference(
    app: Any,
    *,
    status: ReferenceStatus = ReferenceStatus.PROBLEM,
    doi: str = "10.1234/ref.09",
    title: str = "Evaluasi Program Pangan Komunitas Pesisir",
) -> uuid.UUID:
    dataset = app.state.dataset
    reference = Reference(
        id=uuid.uuid4(),
        project_id=dataset.project.id,
        run_id=dataset.run.id,
        raw_text=f"Andi Pratama (2020). {title}.",
        raw_hash=uuid.uuid4().hex,
        doi=doi,
        title=title,
        authors="Andi Pratama",
        year=2020,
        journal="Jurnal Fiktif Pangan",
        status=status,
        retraction_note="Ditarik oleh penerbit." if status == ReferenceStatus.PROBLEM else None,
    )
    async with app.state.session_factory() as session:
        session.add(reference)
        await session.commit()
    return reference.id


def _clients(
    crossref_handler: Any,
    openalex_handler: Any,
) -> tuple[httpx.AsyncClient, CrossrefClient, OpenAlexClient]:
    http_client = mock_client(
        lambda request: (
            crossref_handler(request)
            if "api.crossref.org" in str(request.url)
            else openalex_handler(request)
        )
    )
    crossref = CrossrefClient(
        mailto="contoh@telisik.test",
        client=http_client,
        retry_delays=(),
        jitter=False,
    )
    openalex = OpenAlexClient(
        mailto="contoh@telisik.test",
        client=http_client,
        retry_delays=(),
        jitter=False,
    )
    return http_client, crossref, openalex


async def test_find_replacement_menggabungkan_kandidat_dua_sumber(app: Any) -> None:
    reference_id = await _seed_reference(app)
    http_client, crossref, openalex = _clients(
        lambda _request: tape_response("api/crossref/06_crossref_search_200.json"),
        lambda _request: tape_response("api/openalex/04_openalex_200.json"),
    )
    try:
        result = await find_replacement(
            {"reference_id": str(reference_id), "reason": "retracted", "limit": 5},
            session_factory=app.state.session_factory,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    assert result["ok"] is True
    data = result["data"]
    assert data["none_found"] is False
    assert data["searched_sources"] == ["crossref", "openalex"]
    assert len(data["candidates"]) == 1
    candidate = data["candidates"][0]
    assert candidate["doi"] == "10.1234/jfk.2021.008"
    assert candidate["source"] == "crossref"
    assert candidate["reason"] == "topik serupa"
    assert 0 < candidate["metadata_match_score"] <= 100


async def test_find_replacement_tanpa_kandidat_mengembalikan_none_found(app: Any) -> None:
    reference_id = await _seed_reference(app)

    def empty(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"found": False, "candidates": []})

    http_client, crossref, openalex = _clients(empty, empty)
    try:
        result = await find_replacement(
            {"reference_id": str(reference_id), "reason": "retracted"},
            session_factory=app.state.session_factory,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    assert result["ok"] is True
    assert result["data"] == {
        "candidates": [],
        "searched_sources": ["crossref", "openalex"],
        "none_found": True,
    }


async def test_find_replacement_membuang_kandidat_ditarik(app: Any) -> None:
    reference_id = await _seed_reference(app)

    def empty(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"found": False, "candidates": []})

    def retracted(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "found": True,
                "candidates": [
                    {
                        "doi": "10.1234/retracted.2024",
                        "title": "Artikel Pengganti yang Ditarik",
                        "authors": ["Andi Pratama"],
                        "year": 2024,
                        "journal": "Jurnal Fiktif Pangan",
                        "is_retracted": True,
                    }
                ],
            },
        )

    http_client, crossref, openalex = _clients(empty, retracted)
    try:
        result = await find_replacement(
            {"reference_id": str(reference_id), "reason": "retracted"},
            session_factory=app.state.session_factory,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    assert result["ok"] is True
    assert result["data"]["candidates"] == []
    assert result["data"]["none_found"] is True


async def test_find_replacement_melanjutkan_saat_satu_sumber_gagal(app: Any) -> None:
    reference_id = await _seed_reference(app)
    http_client, crossref, openalex = _clients(
        lambda _request: httpx.Response(500, json={"error": "unavailable"}),
        lambda _request: tape_response("api/openalex/04_openalex_200.json"),
    )
    try:
        result = await find_replacement(
            {"reference_id": str(reference_id), "reason": "retracted"},
            session_factory=app.state.session_factory,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    assert result["ok"] is True
    assert result["data"]["candidates"][0]["source"] == "openalex"


async def test_find_replacement_menolak_masukan_tidak_valid(app: Any) -> None:
    reference_id = await _seed_reference(app)
    http_client, crossref, openalex = _clients(
        lambda _request: httpx.Response(500),
        lambda _request: httpx.Response(500),
    )
    try:
        result = await find_replacement(
            {"reference_id": str(reference_id), "reason": "palsu"},
            session_factory=app.state.session_factory,
            crossref=crossref,
            openalex=openalex,
        )
        missing = await find_replacement(
            {"reference_id": str(uuid.uuid4()), "reason": "retracted"},
            session_factory=app.state.session_factory,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    assert result["ok"] is False
    assert result["error"]["code"] == INVALID_INPUT
    assert missing["ok"] is False
    assert missing["error"]["code"] == REFERENCE_NOT_FOUND
