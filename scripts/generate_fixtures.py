"""Bangkitkan fixtures sintetis untuk Telisik.

Semua isi di berkas ini fiktif. Tidak ada proposal, penulis, atau lembaga nyata.
Hanya memakai pustaka standar supaya dapat dijalankan tanpa dependensi proyek.
"""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures"

GUIDE_PATH = FIXTURES / "guides" / "panduan_hibah_pemula_2027_fiktif.pdf"
DRAFT_PATH = FIXTURES / "drafts" / "proposal_fiktif_v1.docx"
MANIFEST_PATH = FIXTURES / "manifest.json"

SCHEME = "Hibah Penelitian Pemula Fiktif 2027"

GUIDE_RULES = {
    "paper_size": "A4",
    "margin_left_cm": 4.0,
    "margin_top_cm": 3.0,
    "margin_right_cm": 3.0,
    "margin_bottom_cm": 3.0,
    "font_name": "Times New Roman",
    "font_size_pt": 12,
    "line_spacing": 1.5,
    "max_pages": 20,
    "max_title_words": 20,
    "max_budget_idr": 50_000_000,
    "duration_months": 8,
    "max_team_members": 3,
    "min_references": 15,
}

GUIDE_PAGES: list[list[tuple[str, str]]] = [
    [
        ("h1", "Panduan Hibah Penelitian Pemula Fiktif 2027"),
        ("note", "Dokumen fiktif untuk pengujian perangkat lunak. Bukan panduan resmi."),
        ("h2", "1. Ruang Lingkup"),
        (
            "body",
            "Skema ini membiayai penelitian pemula dengan durasi delapan bulan dan "
            "anggaran maksimum lima puluh juta rupiah per usulan.",
        ),
        ("h2", "2. Ketentuan Format Proposal"),
        ("body", "Proposal disusun pada kertas A4 dengan ketentuan berikut."),
        ("rule", "Margin kiri 4 cm; margin atas, kanan, dan bawah 3 cm."),
        ("rule", "Huruf Times New Roman ukuran 12 pt dengan spasi baris 1,5."),
        ("rule", "Panjang proposal maksimum 20 halaman, termasuk lampiran."),
        ("rule", "Judul usulan maksimum 20 kata."),
        ("rule", "Daftar pustaka memuat paling sedikit 15 rujukan."),
    ],
    [
        ("h2", "3. Ketentuan Anggaran dan Tim"),
        ("rule", "Anggaran maksimum Rp50.000.000 untuk 8 bulan pelaksanaan."),
        ("rule", "Jumlah anggota tim maksimum 3 orang, termasuk ketua."),
        ("rule", "Rincian anggaran wajib konsisten dengan total yang diajukan."),
        ("h2", "4. Ketentuan Substansi"),
        ("body", "Setiap kutipan dalam badan proposal wajib muncul di daftar pustaka."),
        ("body", "Setiap rujukan dalam daftar pustaka wajib dikutip di badan proposal."),
        ("body", "Angka durasi, jumlah anggota, dan anggaran wajib sama pada seluruh bagian."),
        ("h2", "5. Pengiriman"),
        ("body", "Berkas akhir dikirim dalam format PDF bersama dokumen pengesahan."),
        ("note", "Berkas DOCX dianjurkan untuk pemeriksaan format yang lebih pasti."),
    ],
]

DRAFT_SECTION_ONE = [
    ("title", "Analisis Kelayakan Anggaran dan Kesiapan Sumber Daya pada Usulan Penelitian Pemula Bidang Ketahanan Pangan Berbasis Komunitas di Wilayah Pesisir Utara Jawa Barat Tahun Anggaran 2027"),
    ("h2", "Abstrak"),
    ("body", "Penelitian ini memetakan kesiapan anggaran dan sumber daya komunitas pesisir untuk program ketahanan pangan. Pendekatan memakai survei dan analisis biaya sederhana."),
    ("h2", "1. Latar Belakang"),
    ("body", "Ketahanan pangan komunitas pesisir memerlukan perencanaan biaya yang teliti (Santoso, 2021). Kajian sebelumnya menekankan pentingnya data pengeluaran rumah tangga (Rahmawati, 2020)."),
    ("body", "Namun, bukti pada wilayah pesisir utara masih terbatas (Hidayat, 2019). Kesenjangan inilah yang hendak diisi penelitian ini."),
    ("h2", "2. Rumusan Masalah"),
    ("body", "Bagaimana kesiapan anggaran komunitas pesisir menghadapi program ketahanan pangan berdurasi 8 bulan?"),
    ("h2", "3. Metode"),
    ("body", "Survei dilakukan pada tiga desa dengan total 120 responden. Analisis memakai statistik deskriptif dan pemeriksaan konsistensi angka."),
]

BUDGET_ITEMS = [
    ("Bahan habis pakai", 24_500_000),
    ("Perjalanan dinas", 18_000_000),
    ("Honorarium narasumber", 12_000_000),
    ("Publikasi dan dokumentasi", 6_500_000),
]

CITATIONS = ["Santoso 2021", "Rahmawati 2020", "Hidayat 2019"]

DRAFT_SECTION_TWO = [
    ("h2", "4. Rencana Anggaran"),
    ("body", "Total anggaran yang diajukan adalah Rp62.500.000 untuk 8 bulan pelaksanaan."),
    ("body", "Rincian: bahan habis pakai Rp24.500.000; perjalanan dinas Rp18.000.000; honorarium narasumber Rp12.000.000; publikasi Rp6.500.000."),
    ("h2", "5. Susunan Tim"),
    ("body", "Tim terdiri atas 4 orang: satu ketua, dua anggota peneliti, dan satu asisten lapangan."),
    ("h2", "6. Daftar Pustaka"),
    ("ref", "Rahmawati, S. (2020). Pola Pengeluaran Rumah Tangga Pesisir. Jurnal Fiktif Ekonomi, 12(2), 101-118."),
    ("ref", "Santoso, B. (2021). Perencanaan Biaya Program Pangan. Jurnal Fiktif Kebijakan, 8(1), 33-49."),
    ("ref", "Pratama, A. (2021). Survei Kesiapan Komunitas. Jurnal Fiktif Sosial, 5(3), 210-225."),
    ("ref", "Lestari, D. (2019). Ketahanan Pangan dan Musim. Jurnal Fiktif Lingkungan, 3(4), 44-58."),
    ("ref", "Nugroho, T. (2020). Analisis Biaya Program Desa. Jurnal Fiktif Ekonomi, 13(1), 77-90."),
    ("ref", "Wibowo, R. (2022). Tata Kelola Dana Desa. Jurnal Fiktif Administrasi, 9(2), 15-29."),
    ("ref", "Sari, M. (2018). Pangan dan Perempuan Pesisir. Jurnal Fiktif Gender, 4(2), 88-102."),
    ("ref", "Kurniawan, Y. (2021). Pendampingan Komunitas. Jurnal Fiktif Pengabdian, 7(1), 5-19."),
    ("ref", "Halim, A. (2020). Evaluasi Program Pangan. Jurnal Fiktif Evaluasi, 6(3), 130-145."),
    ("ref", "Yuliana, E. (2022). Data Rumah Tangga Pesisir. Jurnal Fiktif Statistik, 2(1), 61-74."),
    ("ref", "Firmansyah, H. (2019). Anggaran Partisipatif. Jurnal Fiktif Politik, 11(2), 190-205."),
    ("ref", "Mardiana, P. (2023). Ketahanan Pangan Kawasan Utara. Jurnal Fiktif Wilayah, 10(4), 300-315."),
]

GUIDE_TEXT = {
    "h1": ("F2", 16),
    "h2": ("F2", 13),
    "body": ("F1", 11),
    "rule": ("F1", 11),
    "note": ("F1", 9),
}


def escape_pdf(text: str) -> str:
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def wrap_line(text: str, width: int) -> list[str]:
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= width:
            current = candidate
            continue
        lines.append(current)
        current = word
    if current:
        lines.append(current)
    return lines


class PdfWriter:
    """Menulis PDF 1.4 sederhana dengan font base-14, tanpa dependensi."""

    def __init__(self) -> None:
        self.objects: list[bytes] = []

    def add(self, body: bytes) -> int:
        self.objects.append(body)
        return len(self.objects)

    def save(self, path: Path) -> None:
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for number, body in enumerate(self.objects, start=1):
            offsets.append(len(out))
            out += f"{number} 0 obj\n".encode("ascii") + body + b"\nendobj\n"
        xref_at = len(out)
        size = len(self.objects) + 1
        out += f"xref\n0 {size}\n".encode("ascii")
        out += b"0000000000 65535 f \n"
        for offset in offsets:
            out += f"{offset:010d} 00000 n \n".encode("ascii")
        trailer = f"<< /Size {size} /Root 1 0 R >>"
        out += f"trailer\n{trailer}\nstartxref\n{xref_at}\n%%EOF\n".encode("ascii")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bytes(out))


def page_stream(blocks: list[tuple[str, str]]) -> bytes:
    commands = ["BT"]
    y = 780
    for kind, text in blocks:
        font, size = GUIDE_TEXT[kind]
        width = 88 if kind == "body" else 200
        for line in wrap_line(text, width):
            commands.append(f"/{font} {size} Tf")
            commands.append(f"1 0 0 1 70 {y} Tm")
            commands.append(f"({escape_pdf(line)}) Tj")
            y -= int(size * 1.55)
        y -= 6
    commands.append("ET")
    stream = "\n".join(commands).encode("latin-1")
    return b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream"


def build_guide(path: Path) -> int:
    writer = PdfWriter()
    writer.add(b"<< /Type /Catalog /Pages 2 0 R >>")
    writer.add(b"")  # placeholder halaman, diisi setelah nomor objek diketahui
    writer.add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman /Encoding /WinAnsiEncoding >>")
    writer.add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Times-Bold /Encoding /WinAnsiEncoding >>")
    kids = []
    for blocks in GUIDE_PAGES:
        content = writer.add(page_stream(blocks))
        page = writer.add(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content} 0 R >>".encode("ascii")
        )
        kids.append(page)
    kids_ref = " ".join(f"{number} 0 R" for number in kids)
    writer.objects[1] = f"<< /Type /Pages /Kids [{kids_ref}] /Count {len(kids)} >>".encode("ascii")
    writer.save(path)
    return len(kids)


def docx_text_runs(text: str, *, font: str, half_points: int, bold: bool) -> str:
    bold_xml = "<w:b/>" if bold else ""
    return (
        "<w:r><w:rPr>"
        f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>'
        f"{bold_xml}<w:sz w:val=\"{half_points}\"/><w:szCs w:val=\"{half_points}\"/>"
        f"</w:rPr><w:t xml:space=\"preserve\">{escape(text)}</w:t></w:r>"
    )


def docx_paragraph(text: str, *, font: str, half_points: int, bold: bool, line_twips: int) -> str:
    spacing = f'<w:spacing w:line="{line_twips}" w:lineRule="auto"/>'
    paragraph = "<w:pPr>" + spacing + '<w:jc w:val="both"/></w:pPr>'
    return "<w:p>" + paragraph + docx_text_runs(text, font=font, half_points=half_points, bold=bold) + "</w:p>"


def docx_section_properties(margins_twips: dict[str, int]) -> str:
    margin = "".join(f' w:{side}="{value}"' for side, value in margins_twips.items())
    return (
        "<w:sectPr><w:pgSz w:w=\"11906\" w:h=\"16838\"/><w:pgMar"
        f'{margin} w:header="709" w:footer="709" w:gutter="0"/></w:sectPr>'
    )


def docx_block(kind: str, text: str, style: dict[str, object]) -> str:
    if kind == "title":
        return docx_paragraph(text, font=style["font"], half_points=28, bold=True, line_twips=360)
    if kind == "h2":
        return docx_paragraph(text, font=style["font"], half_points=style["sz"], bold=True, line_twips=360)
    if kind == "ref":
        return docx_paragraph(text, font=style["font"], half_points=style["sz"], bold=False, line_twips=style["spacing"])
    return docx_paragraph(text, font=style["font"], half_points=style["sz"], bold=False, line_twips=style["spacing"])


def reference_labels() -> list[str]:
    labels = []
    for kind, text in DRAFT_SECTION_TWO:
        if kind != "ref":
            continue
        match = re.match(r"^([^,]+), .+\((\d{4})\)", text)
        if not match:
            raise ValueError(f"label rujukan tidak terbaca: {text}")
        labels.append(f"{match.group(1)} {match.group(2)}")
    return labels


def build_draft(path: Path) -> dict[str, object]:
    style_one = {"font": "Times New Roman", "sz": 24, "spacing": 360}
    style_two = {"font": "Arial", "sz": 22, "spacing": 240}
    body = [docx_block(kind, text, style_one) for kind, text in DRAFT_SECTION_ONE]
    body.extend(
        docx_block("body", f"Rincian anggaran {name}: Rp{amount:,}".replace(",", "."), style_one)
        for name, amount in BUDGET_ITEMS
    )
    body.append("<w:p><w:pPr>" + docx_section_properties({"top": 1701, "right": 1701, "bottom": 1701, "left": 2268}) + "</w:pPr></w:p>")
    body.extend(docx_block(kind, text, style_two) for kind, text in DRAFT_SECTION_TWO)
    body.append(docx_section_properties({"top": 1701, "right": 1701, "bottom": 1701, "left": 1701}))

    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<w:body>" + "".join(body) + "</w:body></w:document>"
    )
    write_docx(path, document)
    return {
        "title_word_count": len(DRAFT_SECTION_ONE[0][1].split()),
        "title_size_pt": 14.0,
        "budget_total_idr": sum(amount for _, amount in BUDGET_ITEMS),
        "budget_claimed_idr": 62_500_000,
        "team_members": 4,
        "reference_count": sum(1 for kind, _ in DRAFT_SECTION_TWO if kind == "ref"),
        "sections": [
            {
                "index": 0,
                "margins_cm": {"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 4.0},
                "font_name": "Times New Roman",
                "font_size_pt": 12.0,
                "line_spacing": 1.5,
                "compliant": True,
            },
            {
                "index": 1,
                "margins_cm": {"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 3.0},
                "font_name": "Arial",
                "font_size_pt": 11.0,
                "line_spacing": 1.0,
                "compliant": False,
                "violations": ["margin_left", "font_name", "font_size", "line_spacing"],
            },
        ],
        "citations": CITATIONS,
        "citations_without_reference": [item for item in CITATIONS if item not in reference_labels()],
        "references_without_citation": [item for item in reference_labels() if item not in CITATIONS],
        "expected_findings": [
            "margin_kiri_bagian_2",
            "huruf_bagian_2",
            "spasi_bagian_2",
            "judul_melebihi_20_kata",
            "anggaran_melebihi_batas",
            "rincian_anggaran_tidak_konsisten",
            "anggota_tim_melebihi_batas",
            "rujukan_kurang_dari_15",
            "kutipan_tanpa_rujukan",
            "rujukan_tanpa_kutipan",
        ],
    }


def write_docx(path: Path, document_xml: str) -> None:
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
        "</Relationships>"
    )
    document_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>"
    )
    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:docDefaults><w:rPrDefault><w:rPr>"
        '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>'
        '<w:sz w:val="24"/><w:szCs w:val="24"/>'
        "</w:rPr></w:rPrDefault>"
        '<w:pPrDefault><w:pPr><w:spacing w:line="360" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
        "</w:docDefaults></w:styles>"
    )
    core = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        "<dc:title>Proposal Fiktif Telisik</dc:title>"
        "<dc:creator>Telisik Fixtures</dc:creator>"
        "<dc:description>Data uji sintetis, bukan proposal nyata.</dc:description>"
        "</cp:coreProperties>"
    )
    app = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        "<Application>Telisik fixtures</Application></Properties>"
    )
    parts = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": root_rels,
        "word/document.xml": document_xml,
        "word/_rels/document.xml.rels": document_rels,
        "word/styles.xml": styles,
        "docProps/core.xml": core,
        "docProps/app.xml": app,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in parts.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 12, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, text.encode("utf-8"))


def tape(source: str, request: str, status: int, body: dict[str, object]) -> dict[str, object]:
    return {
        "source": source,
        "recorded_at": "2026-12-12T00:00:00Z",
        "synthetic": True,
        "request": {"url": request},
        "response": {"status": status, "body": body},
    }


def crossref_work() -> dict[str, object]:
    return {
        "status": "ok",
        "message-type": "work",
        "message-version": "1.0.0",
        "message": {
            "DOI": "10.1234/jmb.2021.001",
            "type": "journal-article",
            "title": ["Pola Pengeluaran Rumah Tangga Pesisir"],
            "container-title": ["Jurnal Fiktif Ekonomi"],
            "author": [{"given": "Siti", "family": "Rahmawati"}],
            "issued": {"date-parts": [[2020, 6, 1]]},
            "published": {"date-parts": [[2020, 6, 1]]},
            "volume": "12",
            "issue": "2",
            "page": "101-118",
            "publisher": "Penerbit Fiktif",
            "URL": "https://doi.org/10.1234/jmb.2021.001",
            "is-referenced-by-count": 7,
            "reference-count": 31,
            "update-to": [],
            "updated-by": [],
        },
    }


def crossref_retracted_work() -> dict[str, object]:
    work = crossref_work()
    message = work["message"]
    assert isinstance(message, dict)
    message.update(
        {
            "DOI": "10.5678/jtp.2020.014",
            "title": ["Evaluasi Program Pangan Komunitas Pesisir"],
            "container-title": ["Jurnal Fiktif Terapan"],
            "author": [{"given": "Andi", "family": "Pratama"}],
            "issued": {"date-parts": [[2020, 3, 1]]},
            "volume": "9",
            "issue": "1",
            "page": "1-14",
            "URL": "https://doi.org/10.5678/jtp.2020.014",
            "updated-by": [
                {
                    "type": "retraction",
                    "DOI": "10.5678/jtp.2020.014.retraction",
                    "updated": "2023-04-01T00:00:00Z",
                }
            ],
        }
    )
    return work


def openalex_work() -> dict[str, object]:
    return {
        "meta": {"count": 1, "db_response_time_ms": 0, "page": 1, "per_page": 1},
        "results": [
            {
                "id": "https://openalex.org/W0000000001",
                "doi": "https://doi.org/10.1234/jfk.2021.008",
                "title": "Perencanaan Biaya Program Pangan",
                "publication_year": 2021,
                "type": "article",
                "is_retracted": False,
                "authorships": [{"author": {"display_name": "Budi Santoso"}}],
                "primary_location": {"source": {"display_name": "Jurnal Fiktif Kebijakan", "issn_l": "0000-0000"}},
                "biblio": {"volume": "8", "issue": "1", "first_page": "33", "last_page": "49"},
                "cited_by_count": 3,
            }
        ],
    }


def doaj_article() -> dict[str, object]:
    return {
        "total": 1,
        "page": 1,
        "pageSize": 1,
        "results": [
            {
                "id": "0000001",
                "created_date": "2021-05-01T00:00:00Z",
                "bibjson": {
                    "title": "Perencanaan Biaya Program Pangan",
                    "year": "2021",
                    "author": [{"name": "Budi Santoso"}],
                    "journal": {
                        "title": "Jurnal Fiktif Kebijakan",
                        "volume": "8",
                        "number": "1",
                        "publisher": "Penerbit Fiktif",
                    },
                    "identifier": [{"type": "doi", "id": "10.1234/jfk.2021.008"}],
                    "link": [{"type": "fulltext", "url": "https://contoh.invalid/fulltext/1"}],
                },
            }
        ],
    }


def api_tapes() -> list[dict[str, object]]:
    return [
        tape("crossref", "https://api.crossref.org/works/10.1234/jmb.2021.001", 200, crossref_work()),
        tape("crossref", "https://api.crossref.org/works/10.5678/jtp.2020.014", 200, crossref_retracted_work()),
        tape(
            "crossref",
            "https://api.crossref.org/works/10.9999/tidak.ada",
            404,
            {"status": "error", "message-type": "work", "message": "Resource not found."},
        ),
        tape(
            "openalex",
            "https://api.openalex.org/works?filter=doi:10.1234/jfk.2021.008",
            200,
            openalex_work(),
        ),
        tape(
            "openalex",
            "https://api.openalex.org/works?search=ketahanan+pangan+pesisir",
            200,
            {"meta": {"count": 0, "page": 1, "per_page": 25}, "results": []},
        ),
        tape(
            "doaj",
            "https://doaj.org/api/search/articles/doi%3A10.1234%2Fjfk.2021.008",
            200,
            doaj_article(),
        ),
    ]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_tapes(tapes: list[dict[str, object]]) -> list[dict[str, object]]:
    records = []
    for index, payload in enumerate(tapes, start=1):
        source = str(payload["source"])
        status = int(payload["response"]["status"])  # type: ignore[index]
        relative = f"api/{source}/{index:02d}_{source}_{status}.json"
        target = FIXTURES / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        records.append(
            {
                "path": relative,
                "source": source,
                "http_status": status,
                "url": payload["request"]["url"],  # type: ignore[index]
                "sha256": digest(target),
            }
        )
    return records


FIXTURES_README = """# fixtures/

Data uji sintetis untuk Telisik. Tidak ada proposal, penulis, lembaga, atau
jurnal nyata di dalam berkas ini.

| Berkas | Isi |
|---|---|
| `guides/panduan_hibah_pemula_2027_fiktif.pdf` | Panduan hibah fiktif berisi aturan format, anggaran, tim, dan rujukan |
| `drafts/proposal_fiktif_v1.docx` | Draf proposal fiktif dua bagian dengan pelanggaran yang disengaja |
| `api/` | Rekaman respons Crossref, OpenAlex, dan DOAJ yang dibangun tangan |
| `manifest.json` | Nilai yang diharapkan, dipakai uji dan `make seed` |

Rekaman pada `api/` bukan panggilan jaringan. Bentuknya meniru respons asli,
tetapi seluruh DOI, penulis, dan jurnal adalah rekaan. Uji tidak boleh memanggil
layanan luar.

Bangkitkan ulang dengan `make fixtures`, lalu periksa dengan `make seed`.
Hasil bangkit ulang identik karena cap waktu zip dan urutan medan tetap.
"""


def main() -> int:
    pages = build_guide(GUIDE_PATH)
    draft = build_draft(DRAFT_PATH)
    api_records = write_tapes(api_tapes())
    (FIXTURES / "README.md").write_text(FIXTURES_README, encoding="utf-8")
    manifest = {
        "version": 1,
        "synthetic": True,
        "generated_by": "scripts/generate_fixtures.py",
        "scheme": SCHEME,
        "rules": GUIDE_RULES,
        "guide": {
            "path": GUIDE_PATH.relative_to(FIXTURES).as_posix(),
            "pages": pages,
            "sha256": digest(GUIDE_PATH),
        },
        "draft": {
            "path": DRAFT_PATH.relative_to(FIXTURES).as_posix(),
            "sha256": digest(DRAFT_PATH),
            **draft,
        },
        "api": api_records,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"panduan : {GUIDE_PATH.relative_to(ROOT)} ({pages} halaman)")
    print(f"draf    : {DRAFT_PATH.relative_to(ROOT)} ({len(draft['sections'])} bagian)")
    print(f"rekaman : {len(api_records)} berkas di fixtures/api/")
    print(f"manifest: {MANIFEST_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
