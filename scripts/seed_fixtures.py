"""Muat dan periksa fixtures sintetis Telisik.

`make seed` menjalankan berkas ini. Isi fixtures tidak masuk skema produk
(17 tabel) karena model basis data baru dibuat pada Fase 2. Yang dimuat adalah
katalog fixtures di SQLite, dipakai uji dan pemeriksaan konsistensi.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures"
MANIFEST = FIXTURES / "manifest.json"
DB_PATH = FIXTURES / ".seed" / "fixtures.sqlite"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
NS = {"w": W[1:-1]}
TWIPS_PER_CM = 567
LINE_SINGLE_TWIPS = 240


class FixtureError(RuntimeError):
    """Fixtures tidak sesuai manifest."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise FixtureError(message)


def load_manifest() -> dict:
    require(MANIFEST.is_file(), f"manifest tidak ada: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    require(manifest.get("synthetic") is True, "manifest harus menandai data sintetis")
    return manifest


def document_root(draft_path: Path) -> ElementTree.Element:
    with zipfile.ZipFile(draft_path) as archive:
        require("word/document.xml" in archive.namelist(), "DOCX tanpa word/document.xml")
        return ElementTree.fromstring(archive.read("word/document.xml"))


def split_sections(document: ElementTree.Element) -> list[tuple[list[ElementTree.Element], ElementTree.Element]]:
    body = document.find("w:body", NS)
    require(body is not None, "document.xml tanpa w:body")
    sections: list[tuple[list[ElementTree.Element], ElementTree.Element]] = []
    current: list[ElementTree.Element] = []
    for paragraph in body.findall("w:p", NS):
        properties = paragraph.find("w:pPr/w:sectPr", NS)
        current.append(paragraph)
        if properties is not None:
            sections.append((current, properties))
            current = []
    final = body.find("w:sectPr", NS)
    if current:
        require(final is not None, "bagian terakhir tanpa w:sectPr")
        sections.append((current, final))
    return sections


def values(paragraphs: list[ElementTree.Element], tag: str, attribute: str) -> list[str]:
    found = []
    for paragraph in paragraphs:
        for node in paragraph.iter(W + tag):
            value = node.get(W + attribute)
            if value:
                found.append(value)
    return found


def most_common(numbers: list[str]) -> str | None:
    return Counter(numbers).most_common(1)[0][0] if numbers else None


def read_section(paragraphs: list[ElementTree.Element], properties: ElementTree.Element) -> dict:
    margin_node = properties.find("w:pgMar", NS)
    require(margin_node is not None, "w:sectPr tanpa w:pgMar")
    margins = {
        side: round(int(margin_node.get(W + side, "0")) / TWIPS_PER_CM, 2)
        for side in ("top", "right", "bottom", "left")
    }
    size = most_common(values(paragraphs, "sz", "val"))
    line = most_common(values(paragraphs, "spacing", "line"))
    return {
        "margins_cm": margins,
        "font_name": most_common(values(paragraphs, "rFonts", "ascii")),
        "font_size_pt": round(int(size) / 2, 1) if size else None,
        "line_spacing": round(int(line) / LINE_SINGLE_TWIPS, 2) if line else None,
    }


def check_guide(manifest: dict, report: list[tuple[str, str]]) -> None:
    path = FIXTURES / manifest["guide"]["path"]
    require(path.is_file(), f"panduan tidak ada: {path}")
    require(path.read_bytes().startswith(b"%PDF-"), "panduan bukan PDF")
    require(sha256(path) == manifest["guide"]["sha256"], "sha256 panduan tidak cocok")
    pages = len(re.findall(rb"/Type\s*/Page[^s]", path.read_bytes()))
    require(pages == manifest["guide"]["pages"], f"jumlah halaman {pages} tidak cocok manifest")
    report.append(("panduan pdf", f"ok, {pages} halaman"))


def citation_in_text(label: str, text: str) -> bool:
    family, year = label.rsplit(" ", 1)
    return re.search(rf"{re.escape(family)},?\s+{year}", text) is not None


def reference_labels(paragraphs: list[ElementTree.Element]) -> list[str]:
    labels = []
    for paragraph in paragraphs:
        text = "".join(node.text or "" for node in paragraph.iter(W + "t"))
        match = re.match(r"^([^,]+), .+\((\d{4})\)", text)
        if match:
            labels.append(f"{match.group(1)} {match.group(2)}")
    return labels


def parse_claimed_budget(paragraphs: list[ElementTree.Element]) -> int | None:
    for paragraph in paragraphs:
        text = "".join(node.text or "" for node in paragraph.iter(W + "t"))
        match = re.search(r"Rp(\d{1,3}(?:\.\d{3})+)", text)
        if match and "anggaran" in text.lower():
            return int(match.group(1).replace(".", ""))
    return None


def check_draft(manifest: dict, report: list[tuple[str, str]]) -> None:
    expected = manifest["draft"]
    path = FIXTURES / expected["path"]
    require(path.is_file(), f"draf tidak ada: {path}")
    require(sha256(path) == expected["sha256"], "sha256 draf tidak cocok")
    sections = split_sections(document_root(path))
    require(len(sections) == len(expected["sections"]), "jumlah bagian draf tidak cocok manifest")

    rules = manifest["rules"]
    for index, (paragraphs, properties) in enumerate(sections):
        found = read_section(paragraphs, properties)
        want = expected["sections"][index]
        for field in ("margins_cm", "font_name", "font_size_pt"):
            require(found[field] == want[field], f"bagian {index}: {field} {found[field]} != {want[field]}")
        require(abs(found["line_spacing"] - want["line_spacing"]) < 0.01, f"bagian {index}: spasi tidak cocok")
        compliant = (
            found["margins_cm"]["left"] == rules["margin_left_cm"]
            and found["margins_cm"]["top"] == rules["margin_top_cm"]
            and found["margins_cm"]["right"] == rules["margin_right_cm"]
            and found["margins_cm"]["bottom"] == rules["margin_bottom_cm"]
            and found["font_name"] == rules["font_name"]
            and found["font_size_pt"] == float(rules["font_size_pt"])
            and abs(found["line_spacing"] - rules["line_spacing"]) < 0.01
        )
        require(compliant == want["compliant"], f"bagian {index}: status patuh tidak cocok aturan panduan")

    first_section = sections[0][0]
    last_section = sections[-1][0]
    title_sizes = [int(node.get(W + "val")) / 2 for node in first_section[0].iter(W + "sz") if node.get(W + "val")]
    require(
        bool(title_sizes) and max(title_sizes) == expected["title_size_pt"],
        "ukuran huruf judul tidak cocok manifest",
    )
    first_text = "".join(node.text or "" for node in first_section[0].iter(W + "t"))
    require(len(first_text.split()) == expected["title_word_count"], "jumlah kata judul tidak cocok manifest")
    require(len(first_text.split()) > manifest["rules"]["max_title_words"], "judul seharusnya melebihi batas")

    claimed = parse_claimed_budget(last_section)
    require(claimed == expected["budget_claimed_idr"], "anggaran yang diklaim tidak cocok manifest")
    require(claimed > manifest["rules"]["max_budget_idr"], "anggaran seharusnya melebihi batas")
    require(expected["budget_total_idr"] != claimed, "rincian anggaran seharusnya tidak konsisten")

    references = [
        paragraph
        for paragraph in last_section
        if re.match(r"^[A-Z][a-z]+, .+ \(\d{4}\)\.", "".join(node.text or "" for node in paragraph.iter(W + "t")))
    ]
    require(len(references) == expected["reference_count"], "jumlah rujukan tidak cocok manifest")
    require(len(references) < manifest["rules"]["min_references"], "rujukan seharusnya kurang dari batas")

    labels = reference_labels(last_section)
    body_text = " ".join(
        "".join(node.text or "" for node in paragraph.iter(W + "t"))
        for paragraphs, _ in sections
        for paragraph in paragraphs
    )
    for citation in expected["citations"]:
        require(citation_in_text(citation, body_text), f"kutipan tidak ada di badan: {citation}")
    require(
        expected["citations_without_reference"] == [item for item in expected["citations"] if item not in labels],
        "daftar kutipan tanpa rujukan tidak konsisten",
    )
    require(
        expected["references_without_citation"] == [item for item in labels if item not in expected["citations"]],
        "daftar rujukan tanpa kutipan tidak konsisten",
    )
    report.append(
        (
            "draf docx",
            f"ok, {len(sections)} bagian, {len(references)} rujukan, "
            f"{len(expected['references_without_citation'])} tanpa kutipan",
        )
    )


def check_format_cases(manifest: dict, report: list[tuple[str, str]]) -> None:
    records = manifest.get("format_cases", [])
    require(len(records) == 10, "jumlah draf uji format harus 10")
    for record in records:
        path = FIXTURES / record["path"]
        require(path.is_file(), f"draf uji format tidak ada: {path}")
        require(sha256(path) == record["sha256"], f"sha256 draf uji format tidak cocok: {record['path']}")
        expected = record.get("expected", {})
        require(expected.get("format") == "docx", f"draf uji format bukan docx: {record['path']}")
        require(bool(expected.get("sections")), f"draf uji format tanpa bagian: {record['path']}")
    report.append(("draf format", f"ok, {len(records)} draf docx"))
    pdf_records = manifest.get("pdf_cases", [])
    require(len(pdf_records) == 6, "jumlah draf uji format pdf harus 6")
    for record in pdf_records:
        path = FIXTURES / record["path"]
        require(path.is_file(), f"draf uji format pdf tidak ada: {path}")
        require(
            sha256(path) == record["sha256"],
            f"sha256 draf uji format pdf tidak cocok: {record['path']}",
        )
        expected = record.get("expected", {})
        require(expected.get("format") == "pdf", f"draf bukan pdf: {record['path']}")
        require(bool(expected.get("sections")), f"draf pdf tanpa bagian: {record['path']}")
    report.append(("draf format pdf", f"ok, {len(pdf_records)} draf"))


def check_check_cases(manifest: dict, report: list[tuple[str, str]]) -> None:
    """Periksa korpus sitasi dan angka subfase 2.4/2.5."""
    citation_cases = manifest.get("citation_cases", [])
    require(len(citation_cases) == 5, "jumlah draf uji sitasi harus 5")
    total_entries = sum(len(record.get("bibliography", [])) for record in citation_cases)
    require(total_entries == 20, "jumlah entri pustaka uji sitasi harus 20")
    for record in citation_cases:
        path = FIXTURES / record["path"]
        require(path.is_file(), f"draf uji sitasi tidak ada: {path}")
        require(sha256(path) == record["sha256"], f"sha256 draf sitasi tidak cocok: {record['path']}")
        require(bool(record.get("matched")), f"draf sitasi tanpa pasangan: {record['path']}")
    citation_smoke = manifest.get("citation_pdf_smoke")
    require(citation_smoke is not None, "uji asap sitasi PDF tidak ada di manifest")
    path = FIXTURES / citation_smoke["path"]
    require(path.is_file(), f"uji asap sitasi PDF tidak ada: {path}")
    require(sha256(path) == citation_smoke["sha256"], "sha256 uji asap sitasi PDF tidak cocok")
    report.append(("draf sitasi", f"ok, {len(citation_cases)} draf, {total_entries} entri"))

    number_cases = manifest.get("number_cases", [])
    require(len(number_cases) == 5, "jumlah draf uji angka harus 5")
    for record in number_cases:
        path = FIXTURES / record["path"]
        require(path.is_file(), f"draf uji angka tidak ada: {path}")
        require(sha256(path) == record["sha256"], f"sha256 draf angka tidak cocok: {record['path']}")
        require(
            bool(record.get("expected_extracted")),
            f"draf angka tanpa oracle: {record['path']}",
        )
    number_smoke = manifest.get("number_pdf_smoke")
    require(number_smoke is not None, "uji asap angka PDF tidak ada di manifest")
    path = FIXTURES / number_smoke["path"]
    require(path.is_file(), f"uji asap angka PDF tidak ada: {path}")
    require(sha256(path) == number_smoke["sha256"], "sha256 uji asap angka PDF tidak cocok")
    report.append(("draf angka", f"ok, {len(number_cases)} draf + 2 uji asap pdf"))


def check_api(manifest: dict, report: list[tuple[str, str]]) -> None:
    for record in manifest["api"]:
        path = FIXTURES / record["path"]
        require(path.is_file(), f"rekaman tidak ada: {path}")
        require(sha256(path) == record["sha256"], f"sha256 rekaman tidak cocok: {record['path']}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        require(payload["synthetic"] is True, f"rekaman tidak ditandai sintetis: {record['path']}")
        require(payload["source"] == record["source"], f"sumber tidak cocok: {record['path']}")
        require(payload["response"]["status"] == record["http_status"], f"status tidak cocok: {record['path']}")
    report.append(("rekaman api", f"ok, {len(manifest['api'])} berkas"))


BENCHMARK_REFERENCE_IDS = {f"ref-{number:02d}" for number in range(1, 21)}
MISMATCH_REFERENCE_IDS = {"ref-10", "ref-20", "ref-21"}


def check_reference_cases(manifest: dict, report: list[tuple[str, str]]) -> None:
    """Periksa korpus referensi 3.1–3.2 dan buktikan penurunan kuning palsu."""
    cases = manifest.get("reference_cases", [])
    require(len(cases) == 23, "jumlah referensi uji rantai harus 23")
    ids = {str(item["id"]) for item in cases}
    require(len(ids) == 23, "id referensi uji harus unik")
    require(BENCHMARK_REFERENCE_IDS <= ids, "benchmark 3.1 kehilangan referensi")
    require(MISMATCH_REFERENCE_IDS <= ids, "kasus mismatch 3.2 tidak lengkap")
    responses = manifest.get("reference_responses")
    require(responses is not None, "rekaman respons referensi tidak ada di manifest")
    path = FIXTURES / responses["path"]
    require(path.is_file(), f"rekaman respons referensi tidak ada: {path}")
    require(sha256(path) == responses["sha256"], "sha256 respons referensi tidak cocok")
    payload = json.loads(path.read_text(encoding="utf-8"))
    require(payload["synthetic"] is True, "respons referensi tidak ditandai sintetis")
    require(set(payload["cases"]) == ids, "kasus respons referensi tidak cocok manifest")

    baseline = 0
    chain = 0
    for item in cases:
        expected = item.get("expected") or {}
        require(expected.get("crossref_only") in {"verified", "review", "problem"}, "status baseline tidak sah")
        require(expected.get("chain") in {"verified", "review", "problem"}, "status rantai tidak sah")
        require(bool(expected.get("attempts")), f"percobaan kosong: {item['id']}")
        if item["id"] not in BENCHMARK_REFERENCE_IDS:
            continue
        baseline += expected["crossref_only"] == "review"
        chain += expected["chain"] == "review"

    for item in cases:
        if item["id"] not in MISMATCH_REFERENCE_IDS:
            continue
        expected = item.get("expected") or {}
        require(expected.get("chain") == "review", f"mismatch tidak review: {item['id']}")
        require(expected.get("verified_via") is None, f"mismatch punya sumber terverifikasi: {item['id']}")
        require(isinstance(expected.get("candidate"), dict), f"kandidat mismatch tidak ada: {item['id']}")

    demo = manifest.get("reference_demo", [])
    require(demo and set(demo) <= ids, "kasus demo referensi tidak ada di manifest")
    reduction = (baseline - chain) / baseline
    require(reduction >= 0.30, f"penurunan kuning palsu {reduction:.2f} di bawah 30 persen")
    report.append(
        (
            "referensi rantai",
            f"ok, 23 kasus (20 benchmark), review {baseline} -> {chain} ({reduction:.0%}), 3 mismatch",
        )
    )


def check_retraction(manifest: dict) -> None:
    doi_updated_by = "10.5678/jtp.2020.014"
    doi_update_to = "10.1234/ref.update_to"
    for doi, field in [(doi_updated_by, "updated-by"), (doi_update_to, "update-to")]:
        records = [
            item for item in manifest["api"] if item["source"] == "crossref" and item["url"].endswith(doi)
        ]
        require(len(records) == 1, f"rekaman Crossref untuk {doi} tidak tunggal")
        payload = json.loads((FIXTURES / records[0]["path"]).read_text(encoding="utf-8"))
        updates = payload["response"]["body"]["message"].get(field, [])
        require(any(update.get("type") == "retraction" for update in updates), f"rekaman penarikan tanpa {field}")


def write_catalog(manifest: dict, report: list[tuple[str, str]]) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    with connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS fixture ("
            "kind TEXT NOT NULL, path TEXT PRIMARY KEY, sha256 TEXT NOT NULL, size_bytes INTEGER NOT NULL)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS api_recording ("
            "path TEXT PRIMARY KEY, source TEXT NOT NULL, http_status INTEGER NOT NULL, url TEXT NOT NULL, sha256 TEXT NOT NULL)"
        )
        connection.execute("DELETE FROM fixture")
        connection.execute("DELETE FROM api_recording")
        fixtures = (
            [("guide", manifest["guide"]), ("draft", manifest["draft"])]
            + [("format_case", item) for item in manifest.get("format_cases", [])]
            + [("pdf_case", item) for item in manifest.get("pdf_cases", [])]
        )
        for kind, item in fixtures:
            path = FIXTURES / item["path"]
            connection.execute(
                "INSERT INTO fixture (kind, path, sha256, size_bytes) VALUES (?, ?, ?, ?)",
                (kind, item["path"], item["sha256"], path.stat().st_size),
            )
        for record in manifest["api"]:
            connection.execute(
                "INSERT INTO api_recording (path, source, http_status, url, sha256) VALUES (?, ?, ?, ?, ?)",
                (record["path"], record["source"], record["http_status"], record["url"], record["sha256"]),
            )
        rows = connection.execute("SELECT (SELECT COUNT(*) FROM fixture) + (SELECT COUNT(*) FROM api_recording)").fetchone()[0]
    connection.close()
    report.append(("katalog sqlite", f"{DB_PATH.relative_to(ROOT)} ({rows} baris)"))


def print_report(report: list[tuple[str, str]]) -> None:
    width = max(len(name) for name, _ in report)
    for name, value in report:
        print(f"{name.ljust(width)}  {value}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Muat dan periksa fixtures sintetis Telisik")
    parser.add_argument("--check", action="store_true", help="periksa saja, tanpa menulis katalog SQLite")
    arguments = parser.parse_args()

    report: list[tuple[str, str]] = []
    try:
        manifest = load_manifest()
        report.append(("manifest", f"ok, versi {manifest['version']}"))
        check_guide(manifest, report)
        check_draft(manifest, report)
        check_format_cases(manifest, report)
        check_check_cases(manifest, report)
        check_api(manifest, report)
        check_reference_cases(manifest, report)
        check_retraction(manifest)
        report.append(("rekaman penarikan", "ok, updated-by terdeteksi"))
        if not arguments.check:
            write_catalog(manifest, report)
    except FixtureError as error:
        print(f"GAGAL: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, zipfile.BadZipFile, ElementTree.ParseError) as error:
        print(f"GAGAL: fixtures tidak dapat dibaca: {error}", file=sys.stderr)
        return 1

    print_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
