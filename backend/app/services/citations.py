"""Pemeriksa sitasi dua arah 2.4: kutipan badan dan daftar pustaka.

Pencocokan memakai ``rapidfuzz`` ``token_set_ratio`` ambang 90 sesuai
``docs/KONTRAK_API.md`` §6.5. IEEE dicocokkan lewat label nomor karena
kutipannya tidak memuat nama penulis. Tidak ada jaringan dan tidak ada nilai
acak; urutan masukan selalu dipertahankan.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from rapidfuzz import fuzz

from app.services.document_text import TextBlock

MATCH_THRESHOLD = 90
BIBLIOGRAPHY_HEADING = re.compile(
    r"^(?:(?:\d+(?:\.\d+)*|[IVXLC]+)[.)]?\s+)?"
    r"(?:daftar\s+pustaka|daftar\s+rujukan|referensi|references?|bibliography)\s*:?\s*$",
    re.IGNORECASE,
)
PARENTHETICAL = re.compile(r"\(([^()]{1,240})\)")
NARRATIVE = re.compile(
    r"\b([A-Z][A-Za-z'\-]+)"
    r"(?:\s+(?:et\s+al\.?|dkk\.?))?"
    r"(?:\s+(?:dan|&|and)\s+[A-Z][A-Za-z'\-]+)?"
    r"\s*\((\d{4})\)"
)
IEEE_CITATION = re.compile(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\]")
IEEE_LABEL = re.compile(r"^\[(\d+)\]\s*")
YEAR = re.compile(r"\((\d{4})[a-z]?\)")
AUTHOR = re.compile(r"([A-Z][A-Za-z'\-]+),\s*([A-Z]\.(?:\s*[A-Z]\.)*)")
DOI = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")


def _first_surname(text: str) -> str:
    """Ambil nama keluarga pertama dari kutipan atau entri pustaka."""
    cleaned = re.sub(r"\([^)]*\)", " ", text)
    cleaned = cleaned.split(",")[0]
    cleaned = re.split(r"\s+(?:et\s+al\.?|dkk\.?|dan|&|and)\s+", cleaned)[0]
    words = re.findall(r"[A-Za-z'\-]+", cleaned)
    return words[0].casefold() if words else ""


def _normalized(name: str, year: str | None) -> str:
    surname = _first_surname(name)
    if not surname or year is None:
        return ""
    return f"{surname} {year}"


def _is_bibliography_heading(text: str) -> bool:
    return BIBLIOGRAPHY_HEADING.match(text.strip()) is not None


def _split_body(blocks: list[TextBlock]) -> tuple[list[TextBlock], list[TextBlock]]:
    """Pisahkan badan dan daftar pustaka pada heading pertama."""
    for index, block in enumerate(blocks):
        if _is_bibliography_heading(block.text):
            return blocks[:index], blocks[index + 1 :]
    return blocks, []


def _apa_citations(blocks: list[TextBlock]) -> list[dict[str, Any]]:
    found: list[tuple[int, int, dict[str, Any]]] = []
    for block in blocks:
        for match in PARENTHETICAL.finditer(block.text):
            inner = match.group(1)
            offset = 0
            for part in inner.split(";"):
                candidate = part.strip()
                if re.search(r"\b(?:19|20)\d{2}\b", candidate) and re.match(r"^[A-Z]", candidate):
                    year_match = re.search(r"\b((?:19|20)\d{2})\b", candidate)
                    year = year_match.group(1) if year_match else None
                    found.append(
                        (
                            block.paragraph_index,
                            match.start(1) + offset,
                            {
                                "raw": f"({candidate})",
                                "normalized": _normalized(candidate, year),
                                "page": block.page,
                                "paragraph_index": block.paragraph_index,
                                "year": int(year) if year else None,
                            },
                        )
                    )
                offset += len(part) + 1
        for match in NARRATIVE.finditer(block.text):
            name = match.group(1)
            year = match.group(2)
            found.append(
                (
                    block.paragraph_index,
                    match.start(),
                    {
                        "raw": match.group(0),
                        "normalized": _normalized(name, year),
                        "page": block.page,
                        "paragraph_index": block.paragraph_index,
                        "year": int(year),
                    },
                )
            )
    found.sort(key=lambda item: (item[0], item[1]))
    citations = [item[2] for item in found]
    for index, citation in enumerate(citations):
        citation["index"] = index
    return citations


def _expand_ieee(inner: str) -> list[int]:
    numbers: list[int] = []
    for part in re.split(r"\s*,\s*", inner):
        part = part.strip()
        if not part:
            continue
        range_match = re.match(r"^(\d+)\s*[-\u2013]\s*(\d+)$", part)
        if range_match:
            start, end = int(range_match.group(1)), int(range_match.group(2))
            if start <= end and end - start <= 20:
                numbers.extend(range(start, end + 1))
            continue
        if part.isdigit():
            numbers.append(int(part))
    return numbers


def _ieee_citations(blocks: list[TextBlock]) -> list[dict[str, Any]]:
    found: list[tuple[int, int, dict[str, Any]]] = []
    for block in blocks:
        for match in IEEE_CITATION.finditer(block.text):
            for number in _expand_ieee(match.group(1)):
                found.append(
                    (
                        block.paragraph_index,
                        match.start(),
                        {
                            "raw": match.group(0),
                            "normalized": f"[{number}]",
                            "page": block.page,
                            "paragraph_index": block.paragraph_index,
                        },
                    )
                )
    found.sort(key=lambda item: (item[0], item[1]))
    citations = [item[2] for item in found]
    for index, citation in enumerate(citations):
        citation["index"] = index
    return citations


def _parse_reference(raw: str, index: int) -> dict[str, Any]:
    label_match = IEEE_LABEL.match(raw)
    label = int(label_match.group(1)) if label_match else None
    body = raw[label_match.end() :] if label_match else raw
    year_match = YEAR.search(body)
    year = int(year_match.group(1)) if year_match else None
    authors = [match.group(1) for match in AUTHOR.finditer(body)]
    if not authors:
        first = _first_surname(body)
        authors = [first.title()] if first else []
    title = None
    if year_match:
        rest = body[year_match.end() :].lstrip(" .")
        if rest:
            title = re.split(r"\.\s", rest, maxsplit=1)[0].strip() or None
    doi_match = DOI.search(body)
    return {
        "index": index,
        "raw": raw,
        "authors": authors,
        "year": year,
        "title": title,
        "doi": doi_match.group(0) if doi_match else None,
        "label": label,
        "normalized": _normalized(authors[0] if authors else "", str(year) if year else None),
    }


def _bibliography(blocks: list[TextBlock]) -> list[dict[str, Any]]:
    entries = [_parse_reference(block.text, index) for index, block in enumerate(blocks)]
    return [entry for entry in entries if entry["raw"].strip()]


def _pick_style(
    apa: Iterable[dict[str, Any]],
    ieee: Iterable[dict[str, Any]],
) -> str:
    if len(list(ieee)) > len(list(apa)):
        return "ieee"
    return "apa"


def _match_apa(
    citations: list[dict[str, Any]],
    bibliography: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    for citation in citations:
        best: dict[str, Any] | None = None
        for reference in bibliography:
            if not reference["normalized"] or not citation["normalized"]:
                continue
            if citation.get("year") != reference["year"]:
                continue
            score = int(
                round(fuzz.token_set_ratio(citation["normalized"], reference["normalized"]))
            )
            if score < MATCH_THRESHOLD:
                continue
            if (
                best is None
                or score > best["score"]
                or (score == best["score"] and reference["index"] < best["reference_index"])
            ):
                best = {
                    "citation_index": citation["index"],
                    "reference_index": reference["index"],
                    "score": score,
                }
        if best is not None:
            matched.append(best)
    return matched


def _match_ieee(
    citations: list[dict[str, Any]],
    bibliography: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_label = {
        reference["label"]: reference
        for reference in bibliography
        if reference["label"] is not None
    }
    matched: list[dict[str, Any]] = []
    for citation in citations:
        number = int(citation["normalized"].strip("[]"))
        reference = by_label.get(number)
        if reference is not None:
            matched.append(
                {
                    "citation_index": citation["index"],
                    "reference_index": reference["index"],
                    "score": 100,
                }
            )
    return matched


def _public_citation(citation: dict[str, Any]) -> dict[str, Any]:
    return {key: citation[key] for key in ("index", "raw", "normalized", "page", "paragraph_index")}


def _public_reference(reference: dict[str, Any]) -> dict[str, Any]:
    return {key: reference[key] for key in ("index", "raw", "authors", "year", "title", "doi")}


def _skipped_result(style: str) -> dict[str, Any]:
    """Bentuk kosong yang jujur saat sitasi tidak diwajibkan untuk jenis ini."""
    return {
        "style": style,
        "citations": [],
        "bibliography": [],
        "matched": [],
        "unmatched_citations": [],
        "uncited_references": [],
        "skipped": True,
    }


def crosscheck_blocks(
    blocks: list[TextBlock],
    style: str,
    *,
    citation_required: bool = True,
) -> dict[str, Any]:
    """Lintas-cek blok teks; ``style`` sudah divalidasi pemanggil.

    Untuk jenis proposal dengan sitasi opsional (Pendidikan), pemanggil
    mengirim ``citation_required=False`` sehingga pemeriksaan dilewati.
    """
    if not citation_required:
        return _skipped_result(style)
    body, reference_blocks = _split_body(blocks)
    bibliography = _bibliography(reference_blocks)
    apa_citations = _apa_citations(body)
    ieee_citations = _ieee_citations(body)
    chosen = _pick_style(apa_citations, ieee_citations) if style == "auto" else style
    citations = ieee_citations if chosen == "ieee" else apa_citations
    if chosen == "ieee":
        matched = _match_ieee(citations, bibliography)
    else:
        matched = _match_apa(citations, bibliography)

    matched_citations = {item["citation_index"] for item in matched}
    matched_references = {item["reference_index"] for item in matched}
    unmatched = [
        _public_citation(citation)
        for citation in citations
        if citation["index"] not in matched_citations
    ]
    uncited = [
        {"reference_index": reference["index"], "raw": reference["raw"]}
        for reference in bibliography
        if reference["index"] not in matched_references
    ]
    return {
        "style": chosen,
        "citations": [_public_citation(citation) for citation in citations],
        "bibliography": [_public_reference(reference) for reference in bibliography],
        "matched": matched,
        "unmatched_citations": unmatched,
        "uncited_references": uncited,
    }
