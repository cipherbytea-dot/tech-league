"""Uji rantai fallback verifikasi referensi (subfase 3.1).

Seluruh respons berasal dari rekaman ``fixtures/api/references/responses.json``.
Tidak ada panggilan jaringan, waktu tidak dipakai, dan urutan sumber deterministik.
"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import unquote

import httpx
from conftest import FIXTURES, mock_client

from app.db.models import ReferenceStatus, VerifiedVia
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.http import UpstreamError
from app.services.openalex import OpenAlexClient
from app.services.reference_verification import (
    ReferenceQuery,
    metadata_match,
    verify_reference,
)

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
RESPONSES = json.loads(
    (FIXTURES / "api" / "references" / "responses.json").read_text(encoding="utf-8")
)
CASES: list[dict[str, Any]] = MANIFEST["reference_cases"]
BENCHMARK_IDS = frozenset(f"ref-{number:02d}" for number in range(1, 21))
BENCHMARK_CASES = [case for case in CASES if case["id"] in BENCHMARK_IDS]
MISMATCH_IDS = ("ref-10", "ref-20", "ref-21")


def _handler(request: httpx.Request) -> httpx.Response:
    url = unquote(str(request.url))
    source = _source_of(url)
    case = next((item for item in CASES if item["doi"] in url), None)
    assert case is not None, f"Tape referensi tidak ditemukan untuk {url}"
    spec = RESPONSES["cases"][case["id"]][source]
    return httpx.Response(status_code=spec["status"], json=spec["body"])


def _source_of(url: str) -> str:
    if "api.crossref.org" in url:
        return "crossref"
    if "api.openalex.org" in url:
        return "openalex"
    assert "doaj.org" in url, url
    return "doaj"


def _query(case: dict[str, Any]) -> ReferenceQuery:
    return ReferenceQuery(
        raw_text=str(case["raw_text"]),
        doi=str(case["doi"]),
        title=str(case["title"]),
        authors=str(case["authors"]),
        year=int(str(case["year"])),
        journal=str(case["journal"]),
    )


async def _run(case: dict[str, Any], sources=None):
    http_client = mock_client(_handler)
    crossref = CrossrefClient(mailto="contoh@telisik.test", client=http_client)
    openalex = OpenAlexClient(mailto="contoh@telisik.test", client=http_client)
    doaj = DoajClient(client=http_client)
    try:
        return await verify_reference(
            _query(case),
            crossref=crossref,
            openalex=openalex,
            doaj=doaj,
            sources=sources or (VerifiedVia.CROSSREF, VerifiedVia.OPENALEX, VerifiedVia.DOAJ),
        )
    finally:
        await http_client.aclose()


def _attempts(outcome) -> list[tuple[str, bool, int | None]]:
    return [(item.source.value, item.found, item.http_status) for item in outcome.attempts]


async def test_chain_matches_all_expected_cases():
    for case in CASES:
        expected = case["expected"]
        outcome = await _run(case)
        assert outcome.status.value == expected["chain"], case["id"]
        via = outcome.verified_via.value if outcome.verified_via else None
        assert via == expected["verified_via"], case["id"]
        assert _attempts(outcome) == [
            (item["source"], item["found"], item["http_status"]) for item in expected["attempts"]
        ], case["id"]


async def test_verified_cases_report_full_metadata_match():
    verified = [case for case in CASES if case["expected"]["chain"] == "verified"]
    assert len(verified) == 16
    for case in verified:
        outcome = await _run(case)
        assert outcome.metadata_match == {
            "title": 1.0,
            "authors": 1.0,
            "journal": 1.0,
            "year_match": True,
        }


async def test_retracted_reference_is_problem_not_review():
    case = next(item for item in CASES if item["id"] == "ref-09")
    outcome = await _run(case)
    assert outcome.status is ReferenceStatus.PROBLEM
    assert outcome.retraction_note is not None
    assert "Ditarik oleh penerbit" in outcome.retraction_note


async def test_false_review_reduction_is_at_least_thirty_percent():
    baseline_review = 0
    chain_review = 0
    assert len(BENCHMARK_CASES) == 20
    for case in BENCHMARK_CASES:
        baseline = await _run(case, sources=(VerifiedVia.CROSSREF,))
        chain = await _run(case)
        baseline_review += baseline.status is ReferenceStatus.REVIEW
        chain_review += chain.status is ReferenceStatus.REVIEW

    reduction = (baseline_review - chain_review) / baseline_review
    assert baseline_review == 11
    assert chain_review == 3
    assert reduction >= 0.30


async def test_upstream_error_continues_to_next_source():
    class TimeoutClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            raise UpstreamError("UPSTREAM_TIMEOUT", "tidak merespons", retryable=True)

    class FoundClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {
                "source": "doaj",
                "found": True,
                "candidates": [
                    {
                        "doi": "10.1234/ref.19",
                        "title": "Analisis Kebijakan Subsidi Pupuk",
                        "authors": ["Wulan Puspita"],
                        "year": 2016,
                        "journal": "Jurnal Fiktif Pertanian",
                    }
                ],
                "meta": {"http_status": 200, "latency_ms": 41},
            }

    case = next(item for item in CASES if item["id"] == "ref-19")
    outcome = await verify_reference(
        _query(case),
        crossref=TimeoutClient(),
        openalex=TimeoutClient(),
        doaj=FoundClient(),
    )

    assert outcome.status is ReferenceStatus.VERIFIED
    assert outcome.verified_via is VerifiedVia.DOAJ
    assert [item.error_code for item in outcome.attempts[:2]] == [
        "UPSTREAM_TIMEOUT",
        "UPSTREAM_TIMEOUT",
    ]


async def test_title_search_without_doi_falls_back_to_openalex():
    class EmptyClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {"found": False, "candidates": [], "meta": {"http_status": 200}}

    class FoundClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {
                "found": True,
                "candidates": [
                    {
                        "doi": "10.1234/ref.19",
                        "title": "Analisis Kebijakan Subsidi Pupuk",
                        "authors": ["Wulan Puspita"],
                        "year": 2016,
                        "journal": "Jurnal Fiktif Pertanian",
                    }
                ],
                "meta": {"http_status": 200},
            }

    reference = ReferenceQuery(
        raw_text="Puspita, W. (2016). Analisis Kebijakan Subsidi Pupuk.",
        title="Analisis Kebijakan Subsidi Pupuk",
        authors="Wulan Puspita",
        year=2016,
        journal="Jurnal Fiktif Pertanian",
    )
    outcome = await verify_reference(
        reference,
        crossref=EmptyClient(),
        openalex=FoundClient(),
        doaj=EmptyClient(),
    )

    assert outcome.status is ReferenceStatus.VERIFIED
    assert [item.source for item in outcome.attempts] == [
        VerifiedVia.CROSSREF,
        VerifiedVia.OPENALEX,
    ]
    assert outcome.attempts[0].query == "Analisis Kebijakan Subsidi Pupuk"


def test_metadata_match_flags_wrong_identity():
    reference = _query(next(item for item in CASES if item["id"] == "ref-10"))
    match = metadata_match(
        reference,
        {
            "title": "Artikel Lain Tanpa Kaitan dengan Usulan",
            "authors": ["Penulis Lain"],
            "year": 2015,
            "journal": "Jurnal Fiktif Tidak Terkait",
        },
    )
    assert match["title"] < 0.90
    assert match["year_match"] is False


async def test_three_identity_mismatch_cases_are_review():
    """Tiga referensi ber-DOI milik artikel lain berakhir Perlu Ditinjau."""
    cases = {case["id"]: case for case in CASES}
    for case_id in MISMATCH_IDS:
        outcome = await _run(cases[case_id])
        match = outcome.metadata_match
        assert outcome.status is ReferenceStatus.REVIEW, case_id
        assert outcome.verified_via is None, case_id
        assert outcome.retraction_note is None, case_id
        assert match is not None, case_id
        assert match["title"] < 0.90, case_id
        assert match["authors"] < 0.80, case_id
        assert match["journal"] < 0.80, case_id
        assert match["year_match"] is False, case_id
        assert outcome.attempts[-1].found is True, case_id


async def test_doi_mismatch_stops_chain_before_later_source():
    """Sumber berikutnya tidak boleh menyelamatkan DOI yang identitasnya salah."""

    class MismatchClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {
                "found": True,
                "candidates": [
                    {
                        "title": "Artikel Lain Tanpa Kaitan dengan Usulan",
                        "authors": ["Penulis Lain"],
                        "year": 2015,
                        "journal": "Jurnal Fiktif Tidak Terkait",
                    }
                ],
                "meta": {"http_status": 200},
            }

    class MatchingClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {
                "found": True,
                "candidates": [
                    {
                        "title": "Strategi Pemasaran Produk Olahan Laut",
                        "authors": ["Tegar Saputra"],
                        "year": 2022,
                        "journal": "Jurnal Fiktif Bisnis",
                    }
                ],
                "meta": {"http_status": 200},
            }

    case = next(item for item in CASES if item["id"] == "ref-10")
    outcome = await verify_reference(
        _query(case),
        crossref=MismatchClient(),
        openalex=MatchingClient(),
        doaj=MatchingClient(),
    )

    assert outcome.status is ReferenceStatus.REVIEW
    assert [item.source for item in outcome.attempts] == [VerifiedVia.CROSSREF]


async def test_metadata_match_requires_each_field():
    """Judul, penulis, jurnal, dan tahun masing-masing bisa menggagalkan verifikasi."""

    class CandidateClient:
        def __init__(self, candidate: dict[str, Any]) -> None:
            self.candidate = candidate

        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {
                "found": True,
                "candidates": [self.candidate],
                "meta": {"http_status": 200},
            }

    class EmptyClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {"found": False, "candidates": [], "meta": {"http_status": 200}}

    case = next(item for item in CASES if item["id"] == "ref-01")
    base = {
        "title": "Ketahanan Pangan Rumah Tangga Pesisir",
        "authors": ["Santoso, Budi"],
        "year": 2021,
        "journal": "Jurnal Fiktif Kebijakan",
    }
    variants = {
        "title": {**base, "title": "Artikel Lain Tanpa Kaitan dengan Usulan"},
        "authors": {**base, "authors": ["Penulis Lain"]},
        "journal": {**base, "journal": "Jurnal Fiktif Tidak Terkait"},
        "year": {**base, "year": 2020},
    }

    for field, candidate in variants.items():
        outcome = await verify_reference(
            _query(case),
            crossref=CandidateClient(candidate),
            openalex=EmptyClient(),
            doaj=EmptyClient(),
        )
        assert outcome.status is ReferenceStatus.REVIEW, field
        assert outcome.metadata_match is not None, field


async def test_title_only_mismatch_checks_all_sources_and_stays_review():
    """Tanpa DOI, kandidat salah tidak menghentikan rantai; hasil akhir review."""

    class MismatchClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {
                "found": True,
                "candidates": [
                    {
                        "title": "Artikel Lain Tanpa Kaitan dengan Usulan",
                        "authors": ["Penulis Lain"],
                        "year": 2015,
                        "journal": "Jurnal Fiktif Tidak Terkait",
                    }
                ],
                "meta": {"http_status": 200},
            }

    class EmptyClient:
        async def query(self, **_kwargs: Any) -> dict[str, Any]:
            return {"found": False, "candidates": [], "meta": {"http_status": 200}}

    case = next(item for item in CASES if item["id"] == "ref-19")
    reference = ReferenceQuery(
        raw_text=str(case["raw_text"]),
        title=str(case["title"]),
        authors=str(case["authors"]),
        year=int(str(case["year"])),
        journal=str(case["journal"]),
    )
    outcome = await verify_reference(
        reference,
        crossref=MismatchClient(),
        openalex=EmptyClient(),
        doaj=EmptyClient(),
    )

    assert outcome.status is ReferenceStatus.REVIEW
    assert [item.source for item in outcome.attempts] == [
        VerifiedVia.CROSSREF,
        VerifiedVia.OPENALEX,
        VerifiedVia.DOAJ,
    ]
    assert outcome.metadata_match is not None
