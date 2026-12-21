"""Uji deterministik alat ``find_replacement`` dengan klien tersuntik."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from conftest import mock_client, tape_handler

from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.http import UpstreamError
from app.services.openalex import OpenAlexClient
from app.tools.find_replacement import find_replacement

FIXED_NOW = datetime(2026, 12, 13, 8, 30, 0, tzinfo=UTC)
CANDIDATE_DOI = "10.1234/jfk.2021.008"


class _Reference:
    def __init__(
        self,
        *,
        doi: str | None = "10.9999/hilang.2019",
        title: str | None = "Perencanaan Biaya Program Pangan",
        authors: str | None = "Budi Santoso",
        year: int | None = 2021,
        journal: str | None = None,
    ) -> None:
        self.raw_text = "Santoso, B. (2021). Perencanaan Biaya Program Pangan."
        self.doi = doi
        self.title = title
        self.authors = authors
        self.year = year
        self.journal = journal


class _EmptyClient:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def query(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {
            "source": "stub",
            "found": False,
            "candidates": [],
            "meta": {"http_status": 200, "latency_ms": 1, "cached": False},
        }


class _FailingClient:
    async def query(self, **_kwargs: Any) -> dict[str, Any]:
        raise UpstreamError("UPSTREAM_TIMEOUT", "Layanan tidak merespons.", retryable=True)


def _crossref_fixture() -> CrossrefClient:
    return CrossrefClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler("api/crossref/06_crossref_search_200.json")),
        clock=lambda: FIXED_NOW,
    )


def _openalex_fixture() -> OpenAlexClient:
    return OpenAlexClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler("api/openalex/04_openalex_200.json")),
    )


def _doaj_fixture() -> DoajClient:
    return DoajClient(client=mock_client(tape_handler("api/doaj/06_doaj_200.json")))


async def test_replacement_candidates_are_deduplicated_and_scored() -> None:
    crossref, openalex, doaj = _crossref_fixture(), _openalex_fixture(), _doaj_fixture()
    try:
        result = await find_replacement(
            _Reference(),
            reason="not_found",
            limit=5,
            crossref=crossref,
            openalex=openalex,
            doaj=doaj,
        )
    finally:
        await crossref.aclose()
        await openalex.aclose()
        await doaj.aclose()

    assert result["ok"] is True
    assert result["tool"] == "find_replacement"
    data = result["data"]
    assert data["searched_sources"] == ["crossref", "openalex", "doaj"]
    assert data["none_found"] is False
    assert len(data["candidates"]) == 1
    candidate = data["candidates"][0]
    assert candidate["source"] == "crossref"
    assert candidate["doi"] == CANDIDATE_DOI
    assert candidate["journal"] == "Jurnal Fiktif Kebijakan"
    assert candidate["reason"] == "topik serupa"
    assert isinstance(candidate["metadata_match_score"], int)
    assert 0 <= candidate["metadata_match_score"] <= 100
    assert candidate["metadata_match_score"] >= 90


async def test_no_candidate_marks_none_found() -> None:
    clients = [_EmptyClient(), _EmptyClient(), _EmptyClient()]

    result = await find_replacement(
        _Reference(),
        reason="not_found",
        crossref=clients[0],
        openalex=clients[1],
        doaj=clients[2],
    )

    assert result["ok"] is True
    assert result["data"]["candidates"] == []
    assert result["data"]["none_found"] is True
    assert result["data"]["searched_sources"] == ["crossref", "openalex", "doaj"]
    assert clients[0].calls[0]["mode"] == "search"


async def test_failed_source_does_not_stop_other_sources() -> None:
    openalex, doaj = _openalex_fixture(), _doaj_fixture()
    try:
        result = await find_replacement(
            _Reference(),
            reason="retracted",
            crossref=_FailingClient(),
            openalex=openalex,
            doaj=doaj,
        )
    finally:
        await openalex.aclose()
        await doaj.aclose()

    assert result["ok"] is True
    assert result["data"]["none_found"] is False
    assert result["data"]["candidates"][0]["doi"] == CANDIDATE_DOI


async def test_same_doi_as_reference_is_excluded() -> None:
    crossref, openalex, doaj = _crossref_fixture(), _openalex_fixture(), _doaj_fixture()
    try:
        result = await find_replacement(
            _Reference(doi=CANDIDATE_DOI),
            reason="retracted",
            crossref=crossref,
            openalex=openalex,
            doaj=doaj,
        )
    finally:
        await crossref.aclose()
        await openalex.aclose()
        await doaj.aclose()

    assert result["ok"] is True
    assert result["data"]["candidates"] == []
    assert result["data"]["none_found"] is True


async def test_invalid_reason_returns_invalid_input() -> None:
    result = await find_replacement(_Reference(), reason="alasan_lain")

    assert result["ok"] is False
    assert result["data"] is None
    assert result["error"]["code"] == "INVALID_INPUT"
