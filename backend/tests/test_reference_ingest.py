"""Uji ingest daftar pustaka menjadi ``ReferenceQuery`` (murni, tanpa jaringan)."""

from __future__ import annotations

from app.services.reference_ingest import queries_from_bibliography


def test_queries_dari_bibliography_memetakan_medan_dan_urutan():
    entries = [
        {
            "index": 0,
            "raw": (
                "Hidayat, A. (2020). Evaluasi Program Pangan. "
                "Jurnal Fiktif Evaluasi, 6(3), 130-145."
            ),
            "authors": ["Hidayat"],
            "year": 2020,
            "title": "Evaluasi Program Pangan",
            "doi": None,
        },
        {
            "index": 1,
            "raw": (
                "Santoso, B. (2021). Ketahanan Pangan. Jurnal Contoh, 8(1), 1-9. "
                "https://doi.org/10.1234/ref.01"
            ),
            "authors": ["Santoso", "Rahmawati"],
            "year": 2021,
            "title": "Ketahanan Pangan",
            "doi": "10.1234/ref.01",
        },
    ]

    queries = queries_from_bibliography(entries)

    assert [query.raw_text for query in queries] == [entry["raw"] for entry in entries]
    assert queries[0].authors == "Hidayat"
    assert queries[0].title == "Evaluasi Program Pangan"
    assert queries[0].year == 2020
    assert queries[0].journal == "Jurnal Fiktif Evaluasi"
    assert queries[0].doi is None
    assert queries[1].authors == "Santoso, Rahmawati"
    assert queries[1].doi == "10.1234/ref.01"
    assert queries[1].journal == "Jurnal Contoh"


def test_queries_memakai_journal_eksplisit_bila_ada():
    entries = [
        {
            "raw": "Hidayat, A. (2020). Evaluasi Program Pangan. Jurnal Lain, 1(1), 1-2.",
            "authors": ["Hidayat"],
            "year": 2020,
            "title": "Evaluasi Program Pangan",
            "journal": "Jurnal Eksplisit",
        }
    ]

    queries = queries_from_bibliography(entries)

    assert queries[0].journal == "Jurnal Eksplisit"


def test_queries_melewati_entri_tanpa_teks_dan_medan_tidak_valid():
    entries = [
        {"raw": ""},
        {"raw": "   "},
        {"raw": "Tanpa judul.", "authors": None, "year": True},
        "bukan objek",
    ]

    queries = queries_from_bibliography(entries)  # type: ignore[arg-type]

    assert len(queries) == 1
    assert queries[0].title is None
    assert queries[0].journal is None
    assert queries[0].authors is None
    assert queries[0].year is None


def test_queries_tanpa_judul_tidak_mengarang_jurnal():
    entries = [
        {
            "raw": "Catatan singkat tanpa struktur bibliografi.",
            "authors": [],
            "year": None,
            "title": None,
        }
    ]

    queries = queries_from_bibliography(entries)

    assert queries[0].journal is None
    assert queries[0].authors is None
