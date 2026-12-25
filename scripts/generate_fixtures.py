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

GUIDE_PATH = FIXTURES / "guides" / "panduan_proposal_pemula_2027_fiktif.pdf"
DRAFT_PATH = FIXTURES / "drafts" / "proposal_fiktif_v1.docx"
MANIFEST_PATH = FIXTURES / "manifest.json"

SCHEME = "Proposal Penelitian Pemula Fiktif 2027"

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
        ("h1", "Panduan Proposal Penelitian Pemula Fiktif 2027"),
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

GUIDE_RULE_HEADERS = (
    "Kode",
    "Ketentuan",
    "Kategori",
    "Metode",
    "Severity",
    "Params",
)

GUIDE_RULE_ROWS: list[tuple[str, str, str, str, str, str]] = [
    ("PAPER_SIZE", "Proposal memakai kertas A4.", "format", "pasti", "penggugur", '{"paper_size":"A4"}'),
    ("MARGIN_KIRI_MIN", "Margin kiri minimal 4 cm.", "format", "pasti", "penggugur", '{"min_cm":4.0}'),
    ("MARGIN_ATAS_MIN", "Margin atas minimal 3 cm.", "format", "pasti", "penggugur", '{"min_cm":3.0}'),
    ("MARGIN_KANAN_MIN", "Margin kanan minimal 3 cm.", "format", "pasti", "penggugur", '{"min_cm":3.0}'),
    ("MARGIN_BAWAH_MIN", "Margin bawah minimal 3 cm.", "format", "pasti", "penggugur", '{"min_cm":3.0}'),
    (
        "FONT_NAME",
        "Badan proposal memakai huruf Times New Roman.",
        "format",
        "pasti",
        "penggugur",
        '{"family":"Times New Roman"}',
    ),
    ("FONT_SIZE", "Ukuran huruf badan proposal 12 pt.", "format", "pasti", "penggugur", '{"pt":12.0}'),
    ("LINE_SPACING", "Spasi baris proposal 1,5.", "format", "pasti", "penggugur", '{"value":1.5}'),
    ("MAX_PAGES", "Panjang proposal maksimum 20 halaman.", "format", "pasti", "penggugur", '{"max":20}'),
    (
        "MAX_TITLE_WORDS",
        "Judul usulan maksimum 20 kata.",
        "format",
        "pasti",
        "catatan",
        '{"max_words":20}',
    ),
    (
        "MIN_REFERENCES",
        "Daftar pustaka paling sedikit 15 rujukan.",
        "sitasi",
        "pasti",
        "penggugur",
        '{"min":15}',
    ),
    (
        "MAX_BUDGET",
        "Anggaran maksimum Rp50.000.000.",
        "angka",
        "pasti",
        "penggugur",
        '{"max_idr":50000000}',
    ),
    ("DURATION_MONTHS", "Durasi pelaksanaan 8 bulan.", "angka", "pasti", "penggugur", '{"months":8}'),
    (
        "MAX_TEAM_MEMBERS",
        "Anggota tim maksimum 3 orang.",
        "angka",
        "pasti",
        "penggugur",
        '{"max":3}',
    ),
    (
        "BUDGET_CONSISTENCY",
        "Rincian anggaran konsisten dengan total.",
        "angka",
        "pasti",
        "penggugur",
        "{}",
    ),
    (
        "CITATION_TWO_WAY",
        "Setiap kutipan dan rujukan harus saling cocok.",
        "sitasi",
        "pasti",
        "penggugur",
        "{}",
    ),
    (
        "NUMBER_CONSISTENCY",
        "Angka durasi, anggota, dan anggaran harus sama.",
        "angka",
        "pasti",
        "penggugur",
        "{}",
    ),
    (
        "FINAL_FORMAT_PDF",
        "Berkas akhir dikirim dalam format PDF.",
        "administratif",
        "pasti",
        "catatan",
        '{"format":"pdf"}',
    ),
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


def table_page_stream() -> bytes:
    """Halaman tabel aturan: garis tabel nyata supaya dapat diekstrak pdfplumber."""
    columns = (35, 128, 308, 352, 394, 441, 555)
    row_height = 23
    top = 740
    bottom = top - row_height * (len(GUIDE_RULE_ROWS) + 1)
    commands = ["BT", "/F2 11 Tf", "1 0 0 1 35 790 Tm", "(6. Tabel Aturan Ringkas) Tj"]
    commands += [
        "/F1 8 Tf",
        "1 0 0 1 35 774 Tm",
        "(Tabel ini merangkum aturan pada bagian 1 sampai 5 untuk pembacaan mesin.) Tj",
        "ET",
        "0.6 w",
    ]
    for index in range(len(GUIDE_RULE_ROWS) + 2):
        y = top - index * row_height
        commands.append(f"{columns[0]} {y} m {columns[-1]} {y} l S")
    for x in columns:
        commands.append(f"{x} {top} m {x} {bottom} l S")

    rows = [GUIDE_RULE_HEADERS, *GUIDE_RULE_ROWS]
    for row_index, row in enumerate(rows):
        y = top - row_index * row_height - 15
        font = "F2" if row_index == 0 else "F1"
        size = 7 if row_index == 0 else 6.5
        commands.append("BT")
        commands.append(f"/{font} {size} Tf")
        for column_index, value in enumerate(row):
            x = columns[column_index] + 3
            commands.append(f"1 0 0 1 {x} {y} Tm")
            commands.append(f"({escape_pdf(value)}) Tj")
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
    streams = [page_stream(blocks) for blocks in GUIDE_PAGES]
    streams.append(table_page_stream())
    for stream in streams:
        content = writer.add(stream)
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


# --- Sepuluh draf uji pengukuran format (subfase 2.1) ----------------------

FORMAT_CASES_DIR = FIXTURES / "drafts" / "format_cases"
CM_TWIPS = 1440 / 2.54
A4_CM = {"width": 21.0, "height": 29.7}
LANDSCAPE_CM = {"width": 29.7, "height": 21.0}
STANDARD_MARGINS_CM = {"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 4.0}
STANDARD_DEFAULTS = {"font": "Times New Roman", "size_pt": 12.0, "line_spacing": 1.5}
PROSE_LONG = (
    "Pemeriksaan format membandingkan setiap nilai pada dokumen dengan ketentuan "
    "panduan proposal, lalu melaporkan selisihnya tanpa mengubah berkas asli. "
    "Kalimat ini sengaja panjang agar bobot karakter stabil."
)
PROSE_SHORT = "Ringkasan singkat."
TITLE_TEXT = (
    "Analisis Kelayakan Anggaran dan Kesiapan Sumber Daya pada Usulan Penelitian Pemula"
)


def cm_to_twips(value: float) -> int:
    return round(value * CM_TWIPS)


def pt_to_twips(value: float) -> int:
    return round(value * 20)


def pt_to_half_points(value: float) -> int:
    return round(value * 2)


def body(text: str, **overrides: object) -> dict[str, object]:
    paragraph: dict[str, object] = {
        "text": text,
        "font": None,
        "theme": None,
        "size_pt": None,
        "bold": False,
        "line_spacing": None,
        "line_rule": None,
        "line_pt": None,
        "before_pt": None,
        "after_pt": None,
    }
    paragraph.update(overrides)
    return paragraph


def case_section(
    paragraphs: list[dict[str, object]],
    *,
    margins: dict[str, float] | None = STANDARD_MARGINS_CM,
    page_size: dict[str, float] | None = A4_CM,
    header_cm: float | None = 1.25,
    footer_cm: float | None = 1.25,
    typography: dict[str, object] | None = None,
    line_spacing: float | None = 1.5,
    before_pt: float = 0.0,
    after_pt: float = 0.0,
    footer_field: dict[str, str] | None = None,
    number_format: str | None = None,
) -> dict[str, object]:
    return {
        "paragraphs": paragraphs,
        "margins": margins,
        "page_size": page_size,
        "header_cm": header_cm,
        "footer_cm": footer_cm,
        "expected_typography": typography
        or {"font_name": "Times New Roman", "font_size_pt": 12.0},
        "expected_line_spacing": line_spacing,
        "expected_before_pt": before_pt,
        "expected_after_pt": after_pt,
        "footer_field": footer_field,
        "number_format": number_format,
    }


def format_case_paragraph(
    paragraph: dict[str, object], sect_pr: str | None = None
) -> str:
    properties: list[str] = []
    if paragraph["line_spacing"] is not None:
        spacing = round(float(paragraph["line_spacing"]) * 240)
        properties.append(f'<w:spacing w:line="{spacing}" w:lineRule="auto"/>')
    elif paragraph["line_pt"] is not None:
        rule = str(paragraph["line_rule"] or "exact")
        line = pt_to_twips(float(paragraph["line_pt"]))
        properties.append(f'<w:spacing w:line="{line}" w:lineRule="{rule}"/>')
    if paragraph["before_pt"] is not None or paragraph["after_pt"] is not None:
        attributes = ""
        if paragraph["before_pt"] is not None:
            attributes += f' w:before="{pt_to_twips(float(paragraph["before_pt"]))}"'
        if paragraph["after_pt"] is not None:
            attributes += f' w:after="{pt_to_twips(float(paragraph["after_pt"]))}"'
        properties.append(f"<w:spacing{attributes}/>")
    if sect_pr is not None:
        properties.append(sect_pr)
    paragraph_properties = (
        "<w:pPr>" + "".join(properties) + "</w:pPr>" if properties else ""
    )

    run_properties: list[str] = []
    if paragraph["font"] is not None:
        font = escape(str(paragraph["font"]))
        run_properties.append(f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>')
    elif paragraph["theme"] is not None:  # type: ignore[operator]
        theme = escape(str(paragraph["theme"]))
        run_properties.append(
            f'<w:rFonts w:asciiTheme="{theme}" w:hAnsiTheme="{theme}"/>'
        )
    if paragraph["size_pt"] is not None:
        half_points = pt_to_half_points(float(paragraph["size_pt"]))
        run_properties.append(
            f'<w:sz w:val="{half_points}"/><w:szCs w:val="{half_points}"/>'
        )
    if paragraph["bold"]:
        run_properties.append("<w:b/>")
    run_properties_xml = (
        "<w:rPr>" + "".join(run_properties) + "</w:rPr>" if run_properties else ""
    )
    text = escape(str(paragraph["text"]))
    return (
        f"<w:p>{paragraph_properties}<w:r>{run_properties_xml}"
        f'<w:t xml:space="preserve">{text}</w:t></w:r></w:p>'
    )


def format_case_section_properties(
    section: dict[str, object], footer_rid: str | None
) -> str:
    properties: list[str] = []
    if footer_rid is not None and section["footer_field"] is not None:
        properties.append(f'<w:footerReference w:type="default" r:id="{footer_rid}"/>')
    page_size = section["page_size"]
    if page_size is not None:
        width = cm_to_twips(float(page_size["width"]))  # type: ignore[index]
        height = cm_to_twips(float(page_size["height"]))  # type: ignore[index]
        properties.append(f'<w:pgSz w:w="{width}" w:h="{height}"/>')
    margins = section["margins"]
    if margins is not None:
        attributes = "".join(
            f' w:{side}="{cm_to_twips(float(margins[side]))}"'  # type: ignore[index]
            for side in ("top", "right", "bottom", "left")
        )
        if section["header_cm"] is not None:
            attributes += f' w:header="{cm_to_twips(float(section["header_cm"]))}"'
        if section["footer_cm"] is not None:
            attributes += f' w:footer="{cm_to_twips(float(section["footer_cm"]))}"'
        properties.append(f'<w:pgMar{attributes} w:gutter="0"/>')
    if section["number_format"] is not None:
        properties.append(f'<w:pgNumType w:fmt="{section["number_format"]}"/>')
    return "<w:sectPr>" + "".join(properties) + "</w:sectPr>"


def format_case_styles(defaults: dict[str, object]) -> str:
    run_properties: list[str] = []
    if defaults.get("font") is not None:
        font = escape(str(defaults["font"]))
        run_properties.append(f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>')
    if defaults.get("size_pt") is not None:
        half_points = pt_to_half_points(float(defaults["size_pt"]))
        run_properties.append(
            f'<w:sz w:val="{half_points}"/><w:szCs w:val="{half_points}"/>'
        )
    paragraph_properties: list[str] = []
    if defaults.get("line_spacing") is not None:
        line = round(float(defaults["line_spacing"]) * 240)
        paragraph_properties.append(f'<w:spacing w:line="{line}" w:lineRule="auto"/>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:docDefaults><w:rPrDefault><w:rPr>"
        + "".join(run_properties)
        + "</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>"
        + "".join(paragraph_properties)
        + "</w:pPr></w:pPrDefault></w:docDefaults></w:styles>"
    )


def format_case_footer(align: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:p><w:pPr><w:jc w:val="{align}"/></w:pPr>'
        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        "<w:r><w:t>1</w:t></w:r>"
        '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
    )


def format_case_theme(fonts: dict[str, str]) -> str:
    def font_group(name: str, typeface: str) -> str:
        return (
            f"<a:{name}><a:latin typeface=\"{typeface}\"/>"
            '<a:ea typeface=""/><a:cs typeface=""/></a:' + name + ">"
        )

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'name="Tema Fiktif Telisik"><a:themeElements><a:fontScheme '
        'name="Tema Fiktif Telisik">'
        + font_group("majorFont", fonts.get("major", "Georgia"))
        + font_group("minorFont", fonts.get("minor", "Georgia"))
        + "</a:fontScheme></a:themeElements></a:theme>"
    )


def write_format_case(path: Path, spec: dict[str, object]) -> None:
    defaults = spec["doc_defaults"]
    assert isinstance(defaults, dict)
    theme_fonts = spec.get("theme_fonts")
    assert theme_fonts is None or isinstance(theme_fonts, dict)
    sections = spec["sections"]
    assert isinstance(sections, list)
    has_footer = any(section["footer_field"] is not None for section in sections)
    footer_rid = "rIdFooter" if has_footer else None

    body_parts: list[str] = []
    for section_index, section in enumerate(sections):
        paragraphs = section["paragraphs"]
        assert isinstance(paragraphs, list) and paragraphs
        closes_section = (
            section_index < len(sections) - 1
        )
        for paragraph_index, paragraph in enumerate(paragraphs):
            sect_pr = None
            if closes_section and paragraph_index == len(paragraphs) - 1:
                sect_pr = format_case_section_properties(section, footer_rid)
            body_parts.append(format_case_paragraph(paragraph, sect_pr))
    body_parts.append(format_case_section_properties(sections[-1], footer_rid))

    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<w:body>" + "".join(body_parts) + "</w:body></w:document>"
    )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        + (
            '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
            if has_footer
            else ""
        )
        + (
            '<Override PartName="/word/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
            if theme_fonts is not None
            else ""
        )
        + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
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
        + (
            '<Relationship Id="rIdTheme" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>'
            if theme_fonts is not None
            else ""
        )
        + (
            '<Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
            if has_footer
            else ""
        )
        + "</Relationships>"
    )
    core = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        "<dc:title>Draf Uji Format Telisik</dc:title>"
        "<dc:creator>Telisik Fixtures</dc:creator>"
        "<dc:description>Data uji sintetis, bukan proposal nyata.</dc:description>"
        "</cp:coreProperties>"
    )
    pages = spec.get("page_count")
    page_property = f"<Pages>{pages}</Pages>" if pages is not None else ""
    app = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        "<Application>Telisik fixtures</Application>" + page_property + "</Properties>"
    )
    parts = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": root_rels,
        "word/document.xml": document,
        "word/_rels/document.xml.rels": document_rels,
        "word/styles.xml": format_case_styles(defaults),
        "docProps/core.xml": core,
        "docProps/app.xml": app,
    }
    if theme_fonts is not None:
        parts["word/theme/theme1.xml"] = format_case_theme(theme_fonts)
    if has_footer:
        align = "center"
        for section in sections:
            if section["footer_field"] is not None:
                align = str(section["footer_field"].get("align", "center"))
                break
        parts["word/footer1.xml"] = format_case_footer(align)

    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in parts.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 12, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, text.encode("utf-8"))


def format_cases() -> list[dict[str, object]]:
    return [
        {
            "name": "case01_bersih",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": 4,
            "sections": [
                case_section(
                    [
                        body(TITLE_TEXT, size_pt=14.0, bold=True),
                        body(PROSE_LONG),
                    ]
                ),
                case_section([body(PROSE_LONG), body(PROSE_SHORT)]),
            ],
        },
        {
            "name": "case02_margin_bagian_kedua",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": 3,
            "sections": [
                case_section([body(PROSE_LONG)]),
                case_section(
                    [body(PROSE_LONG)],
                    margins={"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 2.5},
                ),
            ],
        },
        {
            "name": "case03_huruf_campur",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": 2,
            "sections": [
                case_section(
                    [
                        body(PROSE_LONG),
                        body(PROSE_LONG + " " + PROSE_LONG, font="Arial", size_pt=11.0),
                    ],
                    typography={"font_name": "Arial", "font_size_pt": 11.0},
                )
            ],
        },
        {
            "name": "case04_spasi_ganda",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": 2,
            "sections": [
                case_section(
                    [
                        body(PROSE_LONG, line_spacing=2.0),
                        body(PROSE_LONG + " " + PROSE_LONG, line_spacing=2.0),
                        body(PROSE_SHORT, line_spacing=1.5),
                    ],
                    line_spacing=2.0,
                )
            ],
        },
        {
            "name": "case05_landscape",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": 1,
            "sections": [case_section([body(PROSE_LONG)], page_size=LANDSCAPE_CM)],
        },
        {
            "name": "case06_tanpa_pgmar",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": None,
            "sections": [
                case_section(
                    [body(PROSE_LONG)],
                    margins=None,
                    header_cm=None,
                    footer_cm=None,
                )
            ],
            "warnings": [
                "Bagian 0: pengaturan margin, header, dan footer tidak ditemukan; "
                "nilai dilaporkan null.",
                "page_count tidak tersedia pada properti dokumen.",
            ],
        },
        {
            "name": "case07_nomor_halaman",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": 5,
            "sections": [
                case_section(
                    [body(PROSE_LONG)],
                    footer_field={"align": "center"},
                    number_format="decimal",
                )
            ],
            "page_numbers": {
                "present": True,
                "position": "bottom_center",
                "format": "arabic",
            },
        },
        {
            "name": "case08_huruf_tema",
            "doc_defaults": STANDARD_DEFAULTS,
            "theme_fonts": {"major": "Georgia", "minor": "Georgia"},
            "page_count": 2,
            "sections": [
                case_section(
                    [
                        body(PROSE_SHORT),
                        body(PROSE_LONG + " " + PROSE_LONG, theme="minorHAnsi"),
                    ],
                    typography={"font_name": "Georgia", "font_size_pt": 12.0},
                )
            ],
        },
        {
            "name": "case09_line_exact",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": 2,
            "sections": [
                case_section(
                    [
                        body(PROSE_LONG, line_rule="exact", line_pt=18.0),
                        body(PROSE_SHORT, line_spacing=1.5),
                    ],
                    line_spacing=None,
                )
            ],
            "warnings": [
                "Bagian 0: lineRule exact tidak dapat dinyatakan sebagai kelipatan baris; "
                "line_spacing dilaporkan null."
            ],
        },
        {
            "name": "case10_tiga_bagian",
            "doc_defaults": STANDARD_DEFAULTS,
            "page_count": 6,
            "sections": [
                case_section([body(PROSE_LONG)]),
                case_section(
                    [
                        body(
                            PROSE_LONG,
                            font="Arial",
                            size_pt=11.0,
                            line_spacing=1.0,
                        )
                    ],
                    page_size=LANDSCAPE_CM,
                    margins={"top": 2.5, "right": 2.5, "bottom": 2.5, "left": 2.5},
                    typography={"font_name": "Arial", "font_size_pt": 11.0},
                    line_spacing=1.0,
                ),
                case_section(
                    [body(PROSE_LONG, line_spacing=1.0)],
                    margins={"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 3.0},
                    line_spacing=1.0,
                ),
            ],
        },
    ]


def expected_for_case(spec: dict[str, object]) -> dict[str, object]:
    defaults = spec["doc_defaults"]
    assert isinstance(defaults, dict)
    theme_fonts = spec.get("theme_fonts") or {}
    assert isinstance(theme_fonts, dict)
    sections = spec["sections"]
    assert isinstance(sections, list)

    expected_sections: list[dict[str, object]] = []
    expected_spacing: list[dict[str, object]] = []
    runs: list[dict[str, object]] = []
    paragraph_index = 0
    for section_index, section in enumerate(sections):
        page_size = section["page_size"]
        expected_sections.append(
            {
                "index": section_index,
                "orientation": (
                    None
                    if page_size is None
                    else (
                        "landscape"
                        if page_size["width"] > page_size["height"]
                        else "portrait"
                    )
                ),
                "page_size_cm": page_size,
                "margins_cm": section["margins"]
                or {side: None for side in ("top", "right", "bottom", "left")},
                "header_cm": section["header_cm"],
                "footer_cm": section["footer_cm"],
                "typography": section["expected_typography"],
            }
        )
        expected_spacing.append(
            {
                "section_index": section_index,
                "line_spacing": section["expected_line_spacing"],
                "before_pt": section["expected_before_pt"],
                "after_pt": section["expected_after_pt"],
            }
        )
        for paragraph in section["paragraphs"]:
            font = paragraph["font"]
            if font is None and paragraph["theme"] is not None:
                theme = str(paragraph["theme"])
                family = "major" if theme.lower().startswith("major") else "minor"
                font = theme_fonts.get(family)
            runs.append(
                {
                    "section_index": section_index,
                    "paragraph_index": paragraph_index,
                    "font": font if font is not None else defaults.get("font"),
                    "size_pt": (
                        paragraph["size_pt"]
                        if paragraph["size_pt"] is not None
                        else defaults.get("size_pt")
                    ),
                    "bold": bool(paragraph["bold"]),
                }
            )
            paragraph_index += 1

    margins_ok = all(
        section["page_size_cm"] is not None
        and all(value is not None for value in section["margins_cm"].values())
        for section in expected_sections
    )
    typography_ok = (
        defaults.get("font") is not None
        and defaults.get("size_pt") is not None
        and all(
            section["typography"]["font_name"] is not None
            and section["typography"]["font_size_pt"] is not None
            for section in expected_sections
        )
    )
    spacing_ok = all(
        entry["line_spacing"] is not None for entry in expected_spacing
    )
    by_aspect = {
        "margins": "pasti" if margins_ok else "perkiraan",
        "typography": "pasti" if typography_ok else "perkiraan",
        "spacing": "pasti" if spacing_ok else "perkiraan",
        "page_numbers": "perkiraan",
    }
    order = {"pasti": 0, "perkiraan": 1, "model": 2}
    overall = max(
        (by_aspect["margins"], by_aspect["typography"], by_aspect["spacing"]),
        key=lambda value: order[value],
    )

    return {
        "format": "docx",
        "overall_confidence": overall,
        "page_count": spec.get("page_count"),
        "confidence_by_aspect": by_aspect,
        "sections": expected_sections,
        "typography": {
            "default_font": defaults.get("font"),
            "default_size_pt": defaults.get("size_pt"),
            "runs": runs,
        },
        "spacing": expected_spacing,
        "page_numbers": spec.get(
            "page_numbers",
            {"present": False, "position": None, "format": None},
        ),
        "warnings": spec.get("warnings", []),
    }


def write_format_cases() -> list[dict[str, object]]:
    FORMAT_CASES_DIR.mkdir(parents=True, exist_ok=True)
    for stale in FORMAT_CASES_DIR.glob("*.docx"):
        stale.unlink()
    records: list[dict[str, object]] = []
    for spec in format_cases():
        name = str(spec["name"])
        path = FORMAT_CASES_DIR / f"{name}.docx"
        write_format_case(path, spec)
        records.append(
            {
                "path": path.relative_to(FIXTURES).as_posix(),
                "sha256": digest(path),
                "expected": expected_for_case(spec),
            }
        )
    return records


# --- Enam draf uji pengukuran format PDF (subfase 2.2) ---------------------

PDF_CASES_DIR = FIXTURES / "drafts" / "format_cases"
PDF_PTS_PER_CM = 72 / 2.54
PDF_CM_PER_PT = 2.54 / 72
PDF_FONTS = {
    "times": ("Times-Roman", 0.683, 0.217, "Times New Roman"),
    "times_bold": ("Times-Bold", 0.683, 0.217, "Times New Roman"),
    "helvetica": ("Helvetica", 0.718, 0.207, "Helvetica"),
    "helvetica_bold": ("Helvetica-Bold", 0.718, 0.207, "Helvetica"),
}
PDF_FONT_ORDER = ["times", "times_bold", "helvetica", "helvetica_bold"]
PDF_ESTIMATE_WARNING = (
    "Nilai PDF hanya perkiraan karena diukur dari kotak teks; "
    "gunakan DOCX untuk hasil pasti."
)
PDF_HEADER_FOOTER_WARNING = (
    "Jarak header dan footer tidak dapat diukur pada PDF; nilai dilaporkan null."
)
PDF_PARAGRAPH_WARNING = (
    "Jarak antar paragraf tidak dapat dipastikan pada PDF; nilai dilaporkan null."
)
PDF_PAGE_NUMBER_WARNING = (
    "Nomor halaman tidak terdeteksi pada lapisan teks PDF; nilai presence false."
)


def pdf_pt(value: float) -> int:
    return round(value * PDF_PTS_PER_CM)


def pdf_text_width(text: str, size_pt: float, font: str) -> float:
    factor = 0.47 if font.startswith("times") else 0.49
    return len(text) * size_pt * factor


def pdf_wrap(text: str, size_pt: float, font: str, width_pt: float) -> list[str]:
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if not current or pdf_text_width(candidate, size_pt, font) <= width_pt:
            current = candidate
            continue
        lines.append(current)
        current = word
    if current:
        lines.append(current)
    return lines


def pdf_page_stream(
    page: dict[str, object], page_index: int
) -> tuple[str, list[dict[str, object]]]:
    size_cm = page["size_cm"]
    margins = page["margins_cm"]
    assert isinstance(size_cm, dict) and isinstance(margins, dict)
    width_pt = pdf_pt(float(size_cm["width"]))
    height_pt = pdf_pt(float(size_cm["height"]))
    left_pt = pdf_pt(float(margins["left"]))
    top_pt = pdf_pt(float(margins["top"]))
    right_pt = pdf_pt(float(margins["right"]))
    spacing = float(page["line_spacing"])
    text_width = width_pt - left_pt - right_pt

    commands = ["BT"]
    rendered: list[dict[str, object]] = []
    cursor = top_pt
    for block in page["blocks"]:  # type: ignore[union-attr]
        font = str(block["font"])
        size = float(block["size_pt"])
        ascent = PDF_FONTS[font][1]
        for line in pdf_wrap(str(block["text"]), size, font, text_width):
            baseline = height_pt - cursor - ascent * size
            commands.append(f"/{PDF_FONT_ORDER.index(font) + 1} {size:g} Tf")
            commands.append(f"1 0 0 1 {left_pt} {baseline:.2f} Tm")
            commands.append(f"({escape_pdf(line)}) Tj")
            rendered.append(
                {
                    "page_index": page_index,
                    "text": line,
                    "font": font,
                    "size_pt": size,
                    "baseline_pt": baseline,
                }
            )
            cursor += spacing * size

    number = page.get("page_number")
    if number is not None:
        assert isinstance(number, dict)
        font = "times"
        size = 10.0
        label = str(number["text"])
        label_width = pdf_text_width(label, size, font)
        position = str(number.get("position", "bottom_center"))
        if position.endswith("left"):
            x_pt = left_pt
        elif position.endswith("right"):
            x_pt = width_pt - right_pt - label_width
        else:
            x_pt = (width_pt - label_width) / 2
        commands.append(f"/{PDF_FONT_ORDER.index(font) + 1} {size:g} Tf")
        commands.append(f"1 0 0 1 {x_pt:.2f} 30.00 Tm")
        commands.append(f"({escape_pdf(label)}) Tj")
    commands.append("ET")
    return "\n".join(commands), rendered


def write_pdf_case(path: Path, spec: dict[str, object]) -> None:
    writer = PdfWriter()
    writer.add(b"<< /Type /Catalog /Pages 2 0 R >>")
    writer.add(b"")  # placeholder halaman
    font_refs = []
    for font in PDF_FONT_ORDER:
        base_font = PDF_FONTS[font][0]
        number = writer.add(
            f"<< /Type /Font /Subtype /Type1 /BaseFont /{base_font} "
            "/Encoding /WinAnsiEncoding >>".encode("ascii")
        )
        font_refs.append(number)
    font_dict = " ".join(
        f"/{index + 1} {number} 0 R" for index, number in enumerate(font_refs)
    )

    kids = []
    for page_index, page in enumerate(spec["pages"]):  # type: ignore[union-attr]
        stream, _ = pdf_page_stream(page, page_index)
        payload = stream.encode("latin-1")
        content = writer.add(
            b"<< /Length "
            + str(len(payload)).encode()
            + b" >>\nstream\n"
            + payload
            + b"\nendstream"
        )
        width_pt = pdf_pt(float(page["size_cm"]["width"]))
        height_pt = pdf_pt(float(page["size_cm"]["height"]))
        number = writer.add(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width_pt} {height_pt}] "
            f"/Resources << /Font << {font_dict} >> >> "
            f"/Contents {content} 0 R >>".encode("ascii")
        )
        kids.append(number)
    kids_ref = " ".join(f"{number} 0 R" for number in kids)
    writer.objects[1] = (
        f"<< /Type /Pages /Kids [{kids_ref}] /Count {len(kids)} >>".encode("ascii")
    )
    writer.save(path)


PDF_PROSE = (
    "Pemeriksaan format membandingkan setiap nilai pada dokumen dengan ketentuan "
    "panduan proposal, lalu melaporkan selisihnya tanpa mengubah berkas asli. "
    "Kalimat ini sengaja panjang agar bobot karakter stabil dan baris terisi "
    "penuh sampai batas margin kanan yang diuji."
)


def pdf_body(text: str, *, font: str = "times", size_pt: float = 12.0) -> dict:
    return {"font": font, "size_pt": size_pt, "text": text}


def pdf_page(
    *,
    size_cm: dict[str, float] | None = None,
    margins_cm: dict[str, float] | None = None,
    line_spacing: float = 1.5,
    blocks: list[dict[str, object]] | None = None,
    page_number: dict[str, str] | None = None,
) -> dict[str, object]:
    return {
        "size_cm": size_cm or dict(A4_CM),
        "margins_cm": margins_cm
        or {"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 4.0},
        "line_spacing": line_spacing,
        "blocks": blocks if blocks is not None else [pdf_body(PDF_PROSE)],
        "page_number": page_number,
    }


def pdf_cases() -> list[dict[str, object]]:
    landscape = {"width": 29.7, "height": 21.0}
    wide = {"top": 2.5, "right": 2.5, "bottom": 2.5, "left": 2.5}
    return [
        {
            "name": "pdf01_bersih",
            "pages": [
                pdf_page(page_number={"text": "1", "position": "bottom_center"}),
                pdf_page(page_number={"text": "2", "position": "bottom_center"}),
            ],
        },
        {"name": "pdf02_tanpa_nomor", "pages": [pdf_page()]},
        {
            "name": "pdf03_landscape",
            "pages": [
                pdf_page(
                    size_cm=landscape,
                    margins_cm=wide,
                    line_spacing=1.0,
                    blocks=[pdf_body(PDF_PROSE, font="helvetica", size_pt=11.0)],
                    page_number={"text": "1", "position": "bottom_right"},
                )
            ],
        },
        {
            "name": "pdf04_huruf_campur",
            "pages": [
                pdf_page(
                    blocks=[
                        pdf_body(
                            "Ringkasan Usulan Penelitian Pemula",
                            font="helvetica_bold",
                            size_pt=14.0,
                        ),
                        pdf_body(PDF_PROSE),
                    ],
                    page_number={"text": "1", "position": "bottom_center"},
                )
            ],
        },
        {
            "name": "pdf05_dua_ukuran",
            "pages": [
                pdf_page(
                    blocks=[pdf_body(PDF_PROSE), pdf_body(PDF_PROSE)],
                    page_number={"text": "1", "position": "bottom_center"},
                ),
                pdf_page(
                    size_cm=landscape,
                    margins_cm=wide,
                    line_spacing=1.0,
                    blocks=[pdf_body(PDF_PROSE, font="helvetica", size_pt=11.0)],
                    page_number={"text": "2", "position": "bottom_right"},
                ),
            ],
        },
        {"name": "pdf06_tanpa_teks", "pages": [pdf_page(blocks=[])]},
    ]


def pdf_dominant(lines: list[dict[str, object]]) -> tuple[str | None, float | None]:
    weights: dict[tuple[str, float], int] = {}
    order: dict[tuple[str, float], int] = {}
    for index, line in enumerate(lines):
        font = str(line["font"])
        key = (PDF_FONTS[font][3], float(line["size_pt"]))
        weights[key] = weights.get(key, 0) + len(str(line["text"]))
        order.setdefault(key, index)
    if not weights:
        return None, None
    best = max(weights, key=lambda key: (weights[key], -order[key]))
    return best


def pdf_sections(spec: dict[str, object]) -> list[dict[str, object]]:
    pages = spec["pages"]
    assert isinstance(pages, list)
    sections: list[dict[str, object]] = []
    for page_index, page in enumerate(pages):
        size_cm = page["size_cm"]
        assert isinstance(size_cm, dict)
        key = (
            float(pdf_pt(float(size_cm["width"]))),
            float(pdf_pt(float(size_cm["height"]))),
        )
        if sections and sections[-1]["key"] == key:
            sections[-1]["pages"].append(page_index)
            continue
        sections.append({"key": key, "pages": [page_index]})
    for section in sections:
        section["rendered"] = [
            line
            for page_index in section["pages"]
            for line in pdf_page_stream(pages[page_index], page_index)[1]
        ]
    return sections


def pdf_expected_section(
    index: int, section: dict[str, object], pages: list[dict[str, object]]
) -> dict[str, object]:
    key = section["key"]
    assert isinstance(key, tuple)
    rendered = section["rendered"]
    assert isinstance(rendered, list)
    first_page = pages[section["pages"][0]]  # type: ignore[index]
    margins = first_page["margins_cm"]
    assert isinstance(margins, dict)
    dominant = pdf_dominant(rendered)

    if not rendered:
        margins_cm: dict[str, object] = {
            side: None for side in ("top", "right", "bottom", "left")
        }
        ranges: dict[str, object] = {}
    else:
        first = rendered[0]
        last = rendered[-1]
        ascent = PDF_FONTS[str(first["font"])][1]
        first_top = float(first["baseline_pt"]) + ascent * float(first["size_pt"])
        descent = PDF_FONTS[str(last["font"])][2]
        bottom_pt = float(last["baseline_pt"]) - descent * float(last["size_pt"])
        left_pt = pdf_pt(float(margins["left"]))
        margins_cm = {
            "top": round((key[1] - first_top) * PDF_CM_PER_PT, 2),
            "right": None,
            "bottom": round(bottom_pt * PDF_CM_PER_PT, 2),
            "left": round(left_pt * PDF_CM_PER_PT, 2),
        }
        ranges = {
            "right": [
                round(float(margins["right"]) - 0.05, 2),
                round(float(margins["right"]) + 2.0, 2),
            ]
        }

    return {
        "index": index,
        "orientation": "landscape" if key[0] > key[1] else "portrait",
        "page_size_cm": {
            "width": round(key[0] * PDF_CM_PER_PT, 2),
            "height": round(key[1] * PDF_CM_PER_PT, 2),
        },
        "margins_cm": margins_cm,
        "margin_ranges_cm": ranges,
        "margin_tolerance_cm": {"top": 0.05, "left": 0.02, "bottom": 0.02},
        "header_cm": None,
        "footer_cm": None,
        "typography": {
            "font_name": dominant[0],
            "font_size_pt": dominant[1],
        },
    }


def pdf_expected_spacing(
    index: int, section: dict[str, object]
) -> dict[str, object]:
    rendered = section["rendered"]
    assert isinstance(rendered, list)
    dominant = pdf_dominant(rendered)
    deltas: list[float] = []
    for previous, current in zip(rendered, rendered[1:]):
        if previous["page_index"] != current["page_index"]:
            continue
        delta = float(previous["baseline_pt"]) - float(current["baseline_pt"])
        if delta > 0:
            deltas.append(delta)
    if len(deltas) < 2 or dominant[1] is None:
        return {
            "section_index": index,
            "line_spacing": None,
            "before_pt": None,
            "after_pt": None,
        }
    deltas.sort()
    return {
        "section_index": index,
        "line_spacing": round(deltas[len(deltas) // 2] / float(dominant[1]), 2),
        "before_pt": None,
        "after_pt": None,
    }


def expected_for_pdf_case(spec: dict[str, object]) -> dict[str, object]:
    pages = spec["pages"]
    assert isinstance(pages, list)
    sections = pdf_sections(spec)

    expected_sections = [
        pdf_expected_section(index, section, pages)
        for index, section in enumerate(sections)
    ]
    spacing = [
        pdf_expected_spacing(index, section)
        for index, section in enumerate(sections)
    ]
    warnings = [PDF_ESTIMATE_WARNING]
    for index, section in enumerate(expected_sections):
        if section["margins_cm"]["top"] is None:
            warnings.append(
                f"Bagian {index}: margin tidak ditemukan pada teks; "
                "nilai dilaporkan null."
            )
        if spacing[index]["line_spacing"] is None:
            warnings.append(
                f"Bagian {index}: spasi baris tidak dapat diukur dari baris teks; "
                "line_spacing dilaporkan null."
            )

    runs: list[dict[str, object]] = []
    for index, section in enumerate(sections):
        for line in section["rendered"]:  # type: ignore[union-attr]
            font = str(line["font"])
            runs.append(
                {
                    "section_index": index,
                    "paragraph_index": len(runs),
                    "font": PDF_FONTS[font][3],
                    "size_pt": line["size_pt"],
                    "bold": "bold" in font,
                }
            )

    numbers = [
        page["page_number"] for page in pages if page.get("page_number") is not None
    ]
    if numbers:
        positions = sorted({str(number["position"]) for number in numbers})
        page_numbers: dict[str, object] = {
            "present": True,
            "position": positions[0] if len(positions) == 1 else None,
            "format": "arabic",
        }
    else:
        page_numbers = {"present": False, "position": None, "format": None}
        warnings.append(PDF_PAGE_NUMBER_WARNING)
    warnings.append(PDF_HEADER_FOOTER_WARNING)
    warnings.append(PDF_PARAGRAPH_WARNING)

    all_lines = [line for section in sections for line in section["rendered"]]
    dominant = pdf_dominant(all_lines)
    return {
        "format": "pdf",
        "overall_confidence": "perkiraan",
        "page_count": len(pages),
        "confidence_by_aspect": {
            "margins": "perkiraan",
            "typography": "perkiraan",
            "spacing": "perkiraan",
            "page_numbers": "perkiraan",
        },
        "sections": expected_sections,
        "typography": {
            "default_font": dominant[0],
            "default_size_pt": dominant[1],
            "runs": runs,
        },
        "spacing": spacing,
        "page_numbers": page_numbers,
        "warnings": warnings,
    }


def write_pdf_cases() -> list[dict[str, object]]:
    PDF_CASES_DIR.mkdir(parents=True, exist_ok=True)
    for stale in PDF_CASES_DIR.glob("*.pdf"):
        stale.unlink()
    records: list[dict[str, object]] = []
    for spec in pdf_cases():
        name = str(spec["name"])
        path = PDF_CASES_DIR / f"{name}.pdf"
        write_pdf_case(path, spec)
        records.append(
            {
                "path": path.relative_to(FIXTURES).as_posix(),
                "sha256": digest(path),
                "expected": expected_for_pdf_case(spec),
            }
        )
    return records


# --- Draf uji pemeriksaan sitasi dan angka (subfase 2.4 dan 2.5) ----------

CHECK_CASES_DIR = FIXTURES / "drafts" / "check_cases"
CHECK_STYLE = {"font": "Times New Roman", "sz": 24, "spacing": 360}
CHECK_MARGINS = {"top": 1701, "right": 1701, "bottom": 1701, "left": 2268}
CHECK_TITLE = "Analisis Ketahanan Pangan Pesisir Berbasis Komunitas"
CHECK_TITLE_OTHER = "Pemetaan Logistik Nelayan Tradisional"


def write_check_docx(path: Path, paragraphs: list[tuple[str, str]]) -> None:
    body = [docx_block(kind, text, CHECK_STYLE) for kind, text in paragraphs]
    body.append(docx_section_properties(CHECK_MARGINS))
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<w:body>" + "".join(body) + "</w:body></w:document>"
    )
    write_docx(path, document)


APA_REFERENCES = [
    "Santoso, B. (2021). Perencanaan Biaya Program Pangan. Jurnal Fiktif Kebijakan, 8(1), 33-49.",
    "Rahmawati, S. (2020). Pola Pengeluaran Rumah Tangga Pesisir. Jurnal Fiktif Ekonomi, 12(2), 101-118.",
    "Pratama, A., & Lestari, D. (2019). Survei Kesiapan Komunitas. Jurnal Fiktif Sosial, 5(3), 210-225.",
    "Nugroho, T. (2018). Analisis Biaya Program Desa. Jurnal Fiktif Ekonomi, 13(1), 77-90. https://doi.org/10.1234/fiktif.2018.004",
]

IEEE_REFERENCES = [
    f"[{index + 1}] " + raw
    for index, raw in enumerate(
        [
            "Santoso, B. (2021). Perencanaan Biaya Program Pangan. Jurnal Fiktif Kebijakan, 8(1), 33-49.",
            "Rahmawati, S. (2020). Pola Pengeluaran Rumah Tangga Pesisir. Jurnal Fiktif Ekonomi, 12(2), 101-118.",
            "Pratama, A., & Lestari, D. (2019). Survei Kesiapan Komunitas. Jurnal Fiktif Sosial, 5(3), 210-225.",
            "Nugroho, T. (2018). Analisis Biaya Program Desa. Jurnal Fiktif Ekonomi, 13(1), 77-90.",
        ]
    )
]


def citation_cases() -> list[dict[str, object]]:
    return [
        {
            "name": "citation01_apa_bersih",
            "style": "apa",
            "expected_style": "apa",
            "body": [
                "Penelitian sebelumnya menekankan perencanaan biaya (Santoso, 2021).",
                "Kajian rumah tangga pesisir memakai data pengeluaran (Rahmawati, 2020).",
                "Survei komunitas dilakukan oleh Pratama et al. (2019).",
                "Analisis biaya desa dijelaskan oleh Nugroho (2018).",
            ],
            "references": APA_REFERENCES,
            "citations": [
                {"raw": "(Santoso, 2021)", "normalized": "santoso 2021"},
                {"raw": "(Rahmawati, 2020)", "normalized": "rahmawati 2020"},
                {"raw": "Pratama et al. (2019)", "normalized": "pratama 2019"},
                {"raw": "Nugroho (2018)", "normalized": "nugroho 2018"},
            ],
            "matched": [[0, 0], [1, 1], [2, 2], [3, 3]],
            "unmatched": [],
            "uncited": [],
        },
        {
            "name": "citation02_apa_dua_arah",
            "style": "apa",
            "expected_style": "apa",
            "body": [
                "Evaluasi program pangan dibahas oleh Hidayat (2020).",
                "Peran perempuan pesisir dijelaskan (Sari, 2021).",
                "Tata kelola dana desa menjadi pembanding (Wibowo, 2019).",
                "Kutipan ini tidak memiliki rujukan (Kurniawan, 2023).",
            ],
            "references": [
                "Hidayat, A. (2020). Evaluasi Program Pangan. Jurnal Fiktif Evaluasi, 6(3), 130-145.",
                "Sari, M. (2021). Pangan dan Perempuan Pesisir. Jurnal Fiktif Gender, 4(2), 88-102.",
                "Wibowo, R. (2019). Tata Kelola Dana Desa. Jurnal Fiktif Administrasi, 9(2), 15-29.",
                "Halim, A. (2022). Anggaran Partisipatif. Jurnal Fiktif Politik, 11(2), 190-205.",
            ],
            "citations": [
                {"raw": "Hidayat (2020)", "normalized": "hidayat 2020"},
                {"raw": "(Sari, 2021)", "normalized": "sari 2021"},
                {"raw": "(Wibowo, 2019)", "normalized": "wibowo 2019"},
                {"raw": "(Kurniawan, 2023)", "normalized": "kurniawan 2023"},
            ],
            "matched": [[0, 0], [1, 1], [2, 2]],
            "unmatched": ["(Kurniawan, 2023)"],
            "uncited": ["Halim, A. (2022). Anggaran Partisipatif. Jurnal Fiktif Politik, 11(2), 190-205."],
        },
        {
            "name": "citation03_ieee_bersih",
            "style": "ieee",
            "expected_style": "ieee",
            "body": [
                "Temuan pertama menjelaskan biaya program [1].",
                "Data rumah tangga dan survei komunitas tersedia [2, 3].",
                "Analisis desa dijelaskan [4].",
            ],
            "references": IEEE_REFERENCES,
            "citations": [
                {"raw": "[1]", "normalized": "[1]"},
                {"raw": "[2, 3]", "normalized": "[2]"},
                {"raw": "[2, 3]", "normalized": "[3]"},
                {"raw": "[4]", "normalized": "[4]"},
            ],
            "matched": [[0, 0], [1, 1], [2, 2], [3, 3]],
            "unmatched": [],
            "uncited": [],
        },
        {
            "name": "citation04_ieee_dua_arah",
            "style": "ieee",
            "expected_style": "ieee",
            "body": [
                "Biaya program dijelaskan [1].",
                "Data rumah tangga tersedia [2].",
                "Analisis desa dijelaskan [4].",
                "Nomor ini tidak ada di daftar pustaka [7].",
            ],
            "references": IEEE_REFERENCES,
            "citations": [
                {"raw": "[1]", "normalized": "[1]"},
                {"raw": "[2]", "normalized": "[2]"},
                {"raw": "[4]", "normalized": "[4]"},
                {"raw": "[7]", "normalized": "[7]"},
            ],
            "matched": [[0, 0], [1, 1], [2, 3]],
            "unmatched": ["[7]"],
            "uncited": [IEEE_REFERENCES[2]],
        },
        {
            "name": "citation05_auto_ieee",
            "style": "auto",
            "expected_style": "ieee",
            "body": [
                "Biaya program dijelaskan [1].",
                "Data rumah tangga tersedia [2].",
                "Survei komunitas tersedia [3].",
                "Kutipan gaya lain muncul (Hidayat, 2020).",
            ],
            "references": IEEE_REFERENCES,
            "citations": [
                {"raw": "[1]", "normalized": "[1]"},
                {"raw": "[2]", "normalized": "[2]"},
                {"raw": "[3]", "normalized": "[3]"},
            ],
            "matched": [[0, 0], [1, 1], [2, 2]],
            "unmatched": [],
            "uncited": [IEEE_REFERENCES[3]],
        },
    ]


def _citation_record(case: dict[str, object]) -> dict[str, object]:
    path = CHECK_CASES_DIR / f"{case['name']}.docx"
    paragraphs = [("h2", "Pendahuluan")] + [
        ("body", text) for text in case["body"]  # type: ignore[union-attr]
    ]
    paragraphs.append(("h2", "Daftar Pustaka"))
    paragraphs.extend(("ref", raw) for raw in case["references"])  # type: ignore[union-attr]
    write_check_docx(path, paragraphs)
    return {
        "name": case["name"],
        "path": path.relative_to(FIXTURES).as_posix(),
        "sha256": digest(path),
        "style": case["style"],
        "expected_style": case["expected_style"],
        "citations": case["citations"],
        "bibliography": case["references"],
        "matched": [tuple(pair) for pair in case["matched"]],  # type: ignore[union-attr]
        "unmatched": case["unmatched"],
        "uncited": case["uncited"],
    }


def write_citation_cases() -> tuple[list[dict[str, object]], dict[str, object]]:
    records = [_citation_record(case) for case in citation_cases()]
    path = CHECK_CASES_DIR / "citation_pdf_smoke.pdf"
    blocks = [
        pdf_body("Pendahuluan"),
        pdf_body("Kajian biaya (Santoso, 2021)."),
        pdf_body("Data pesisir (Rahmawati, 2020)."),
        pdf_body("Survei komunitas (Pratama, 2019)."),
        pdf_body("Kutipan lain (Kurniawan, 2023)."),
        pdf_body("Daftar Pustaka"),
        pdf_body("Santoso, B. (2021). Biaya Program."),
        pdf_body("Rahmawati, S. (2020). Data Pesisir."),
        pdf_body("Pratama, A. (2019). Survei Komunitas."),
        pdf_body("Nugroho, T. (2018). Anggaran Desa."),
    ]
    write_pdf_case(path, {"pages": [pdf_page(blocks=blocks)]})
    smoke = {
        "path": path.relative_to(FIXTURES).as_posix(),
        "sha256": digest(path),
        "style": "apa",
        "expected_style": "apa",
        "citations": 4,
        "bibliography": 4,
        "matched": 3,
        "unmatched": ["(Kurniawan, 2023)"],
        "uncited": ["Nugroho, T. (2018). Anggaran Desa."],
    }
    return records, smoke


def number_cases() -> list[dict[str, object]]:
    return [
        {
            "name": "number01_bersih",
            "claim": 48_000_000,
            "items": [("Bahan habis pakai", 20_000_000), ("Perjalanan dinas", 15_000_000), ("Publikasi", 13_000_000)],
            "durations": [8],
            "members": 3,
            "titles": {"cover": CHECK_TITLE, "abstract": CHECK_TITLE, "attachment": CHECK_TITLE},
            "codes": [],
        },
        {
            "name": "number02_anggaran_melebihi",
            "claim": 55_000_000,
            "items": [("Bahan habis pakai", 22_000_000), ("Perjalanan dinas", 18_000_000), ("Publikasi", 15_000_000)],
            "durations": [8],
            "members": 3,
            "titles": {"cover": CHECK_TITLE, "abstract": CHECK_TITLE, "attachment": CHECK_TITLE},
            "codes": [["BUDGET_OVER_CEILING", "penggugur"]],
        },
        {
            "name": "number03_rincian_tidak_konsisten",
            "claim": 50_000_000,
            "items": [("Bahan habis pakai", 20_000_000), ("Perjalanan dinas", 15_000_000), ("Publikasi", 12_000_000)],
            "durations": [8],
            "members": 3,
            "titles": {"cover": CHECK_TITLE, "abstract": CHECK_TITLE, "attachment": CHECK_TITLE},
            "codes": [["BUDGET_ITEM_MISMATCH", "penggugur"]],
        },
        {
            "name": "number04_durasi_menyimpang",
            "claim": 40_000_000,
            "items": [("Bahan habis pakai", 20_000_000), ("Perjalanan dinas", 12_000_000), ("Publikasi", 8_000_000)],
            "durations": [12, 10],
            "members": 3,
            "titles": {"cover": CHECK_TITLE, "abstract": CHECK_TITLE, "attachment": CHECK_TITLE},
            "codes": [["DURATION_INCONSISTENT", "penggugur"], ["DURATION_OVER_LIMIT", "penggugur"]],
        },
        {
            "name": "number05_anggota_dan_judul",
            "claim": 45_000_000,
            "items": [("Bahan habis pakai", 20_000_000), ("Perjalanan dinas", 15_000_000), ("Publikasi", 10_000_000)],
            "durations": [8],
            "members": 4,
            "titles": {"cover": CHECK_TITLE, "abstract": CHECK_TITLE_OTHER, "attachment": CHECK_TITLE},
            "codes": [["MEMBER_COUNT_OUT_OF_RANGE", "penggugur"], ["TITLE_MISMATCH", "catatan"]],
        },
    ]


def _rupiah_text(value: int) -> str:
    return f"Rp{value:,}".replace(",", ".")


def _number_paragraphs(case: dict[str, object]) -> list[tuple[str, str]]:
    titles = case["titles"]
    assert isinstance(titles, dict)
    paragraphs = [
        ("body", f"Judul: {titles['cover']}"),
        ("body", f"Judul Penelitian: {titles['abstract']}"),
    ]
    paragraphs.extend(
        ("body", f"Penelitian ini direncanakan berdurasi {duration} bulan.")
        for duration in case["durations"]  # type: ignore[union-attr]
    )
    paragraphs.append(("body", f"Total anggaran yang diajukan {_rupiah_text(int(case['claim']))}."))
    paragraphs.extend(
        ("body", f"{label}: {_rupiah_text(int(amount))}")
        for label, amount in case["items"]  # type: ignore[union-attr]
    )
    paragraphs.append(("body", f"Tim terdiri atas {case['members']} orang."))
    paragraphs.append(("body", f"Judul Usulan: {titles['attachment']}"))
    return paragraphs


def _number_expected(case: dict[str, object]) -> dict[str, object]:
    items = case["items"]
    assert isinstance(items, list)
    titles = case["titles"]
    assert isinstance(titles, dict)
    return {
        "budget_total": case["claim"],
        "budget_itemized_total": sum(int(amount) for _, amount in items),
        "budget_ceiling": GUIDE_RULES["max_budget_idr"],
        "duration_months": case["durations"][0],  # type: ignore[index]
        "duration_limit_months": GUIDE_RULES["duration_months"],
        "member_count": case["members"],
        "member_min": None,
        "member_max": GUIDE_RULES["max_team_members"],
        "titles": titles,
    }


def write_number_cases() -> tuple[list[dict[str, object]], dict[str, object]]:
    records = []
    for case in number_cases():
        path = CHECK_CASES_DIR / f"{case['name']}.docx"
        write_check_docx(path, _number_paragraphs(case))
        codes = case["codes"]
        assert isinstance(codes, list)
        records.append(
            {
                "name": case["name"],
                "path": path.relative_to(FIXTURES).as_posix(),
                "sha256": digest(path),
                "expected_extracted": _number_expected(case),
                "mismatch_codes": [code for code, _ in codes],
                "finding_codes": [code for code, _ in codes],
                "severities": {code: severity for code, severity in codes},
            }
        )

    path = CHECK_CASES_DIR / "number_pdf_smoke.pdf"
    smoke_case = number_cases()[0]
    paragraphs = [
        pdf_body("Judul: " + CHECK_TITLE),
        pdf_body("Judul Penelitian: " + CHECK_TITLE),
        pdf_body("Penelitian ini direncanakan berdurasi 8 bulan."),
        pdf_body("Total anggaran yang diajukan Rp48.000.000."),
        pdf_body("Bahan habis pakai: Rp20.000.000"),
        pdf_body("Perjalanan dinas: Rp15.000.000"),
        pdf_body("Publikasi: Rp13.000.000"),
        pdf_body("Tim terdiri atas 3 orang."),
        pdf_body("Judul Usulan: " + CHECK_TITLE),
    ]
    write_pdf_case(path, {"pages": [pdf_page(blocks=paragraphs)]})
    smoke = {
        "path": path.relative_to(FIXTURES).as_posix(),
        "sha256": digest(path),
        "expected_extracted": _number_expected(smoke_case),
        "mismatch_codes": [],
        "finding_codes": [],
    }
    return records, smoke


FIXTURES_README = """# fixtures/
Data uji sintetis untuk Telisik. Tidak ada proposal, penulis, lembaga, atau
jurnal nyata di dalam berkas ini.

| Berkas | Isi |
|---|---|
| `guides/panduan_proposal_pemula_2027_fiktif.pdf` | Panduan proposal fiktif berisi aturan format, anggaran, tim, dan rujukan |
| `drafts/proposal_fiktif_v1.docx` | Draf proposal fiktif dua bagian dengan pelanggaran yang disengaja |
| `drafts/format_cases/*.docx` | Sepuluh draf uji pengukuran format DOCX dengan nilai harapan di manifest |
| `drafts/format_cases/*.pdf` | Enam draf uji pengukuran format PDF dengan rentang nilai harapan di manifest |
| `drafts/check_cases/citation*.docx` | Lima draf uji lintas-cek sitasi, 20 entri pustaka, APA dan IEEE |
| `drafts/check_cases/citation_pdf_smoke.pdf` | Uji asap lintas-cek sitasi pada PDF |
| `drafts/check_cases/number*.docx` | Lima draf uji konsistensi angka: anggaran, durasi, anggota, judul |
| `drafts/check_cases/number_pdf_smoke.pdf` | Uji asap konsistensi angka pada PDF |
| `drafts/penelitian/*.docx` | Tiga draf uji jenis penelitian: bersih, margin menyimpang, sitasi dua arah |
| `drafts/pengabdian/*.docx` | Tiga draf uji jenis pengabdian: bersih, anggaran melebihi, struktur dan mitra |
| `drafts/pendidikan/*.docx` | Tiga draf uji jenis pendidikan: bersih, margin menyimpang, CPMK dan modul kosong |
| `api/references/responses.json` | Rekaman tiga sumber untuk 21 referensi uji: 20 benchmark rantai fallback + 1 mismatch DOAJ |
| `api/` | Rekaman respons Crossref, OpenAlex, dan DOAJ yang dibangun tangan |
| `manifest.json` | Nilai yang diharapkan, dipakai uji dan `make seed` |

Rekaman pada `api/` bukan panggilan jaringan. Bentuknya meniru respons asli,
tetapi seluruh DOI, penulis, dan jurnal adalah rekaan. Uji tidak boleh memanggil
layanan luar.

Bangkitkan ulang dengan `make fixtures`, lalu periksa dengan `make seed`.
Hasil bangkit ulang identik karena cap waktu zip dan urutan medan tetap.
"""


# --- Referensi uji rantai fallback dan kecocokan metadata (3.1–3.2) --------

REFERENCE_RESPONSES_PATH = FIXTURES / "api" / "references" / "responses.json"

# (id, judul, penulis, tahun, jurnal, skenario)
REFERENCE_CASES: tuple[tuple[str, str, str, int, str, str], ...] = (
    (
        "ref-01",
        "Ketahanan Pangan Rumah Tangga Pesisir",
        "Budi Santoso",
        2021,
        "Jurnal Fiktif Kebijakan",
        "crossref",
    ),
    (
        "ref-02",
        "Pola Konsumsi Ikan pada Keluarga Nelayan",
        "Siti Rahmawati",
        2020,
        "Jurnal Fiktif Ekonomi",
        "crossref",
    ),
    (
        "ref-03",
        "Pemberdayaan Kelompok Tani melalui Koperasi",
        "Andi Pratama",
        2019,
        "Jurnal Fiktif Sosial",
        "crossref",
    ),
    (
        "ref-04",
        "Adaptasi Petani terhadap Perubahan Iklim",
        "Dewi Lestari",
        2022,
        "Jurnal Fiktif Lingkungan",
        "crossref",
    ),
    (
        "ref-05",
        "Literasi Keuangan Pelaku Usaha Mikro",
        "Rizky Hidayat",
        2021,
        "Jurnal Fiktif Manajemen",
        "crossref",
    ),
    (
        "ref-06",
        "Partisipasi Warga dalam Musyawarah Desa",
        "Nur Aisyah",
        2018,
        "Jurnal Fiktif Pemerintahan",
        "crossref",
    ),
    (
        "ref-07",
        "Pengelolaan Sampah Berbasis Komunitas",
        "Fajar Nugroho",
        2023,
        "Jurnal Fiktif Perkotaan",
        "crossref",
    ),
    (
        "ref-08",
        "Gizi Balita pada Daerah Pesisir",
        "Maya Kusuma",
        2020,
        "Jurnal Fiktif Kesehatan",
        "crossref",
    ),
    (
        "ref-09",
        "Evaluasi Program Pangan Komunitas Pesisir",
        "Andi Pratama",
        2020,
        "Jurnal Fiktif Terapan",
        "retracted",
    ),
    (
        "ref-10",
        "Strategi Pemasaran Produk Olahan Laut",
        "Tegar Saputra",
        2022,
        "Jurnal Fiktif Bisnis",
        "mismatch",
    ),
    (
        "ref-11",
        "Efisiensi Rantai Pasok Ikan Segar",
        "Intan Permata",
        2021,
        "Jurnal Fiktif Logistik",
        "openalex",
    ),
    (
        "ref-12",
        "Kemitraan Nelayan dengan Pasar Modern",
        "Yoga Maulana",
        2020,
        "Jurnal Fiktif Agribisnis",
        "openalex",
    ),
    (
        "ref-13",
        "Wisata Bahari dan Pendapatan Desa",
        "Laras Widya",
        2019,
        "Jurnal Fiktif Pariwisata",
        "openalex",
    ),
    (
        "ref-14",
        "Kearifan Lokal dalam Konservasi Mangrove",
        "Hendra Gunawan",
        2017,
        "Jurnal Fiktif Pesisir",
        "doaj",
    ),
    (
        "ref-15",
        "Bank Sampah dan Ekonomi Sirkular Desa",
        "Sri Wahyuni",
        2022,
        "Jurnal Fiktif Komunitas",
        "doaj",
    ),
    (
        "ref-16",
        "Pendidikan Anak Nelayan di Sekolah Dasar",
        "Bayu Firmansyah",
        2018,
        "Jurnal Fiktif Pendidikan",
        "doaj",
    ),
    (
        "ref-17",
        "Penguatan Modal Sosial Kelompok Perempuan",
        "Ratna Sari",
        2021,
        "Jurnal Fiktif Gender",
        "doaj",
    ),
    (
        "ref-18",
        "Inovasi Pengolahan Hasil Tangkap",
        "Arif Setiawan",
        2023,
        "Jurnal Fiktif Teknologi",
        "doaj",
    ),
    (
        "ref-19",
        "Analisis Kebijakan Subsidi Pupuk",
        "Wulan Puspita",
        2016,
        "Jurnal Fiktif Pertanian",
        "missing",
    ),
    (
        "ref-20",
        "Tata Kelola Dana Desa dan Transparansi",
        "Galih Ramadhan",
        2020,
        "Jurnal Fiktif Akuntansi",
        "openalex_mismatch",
    ),
    (
        "ref-21",
        "Kolaborasi Nelayan dan Pemerintah Desa",
        "Salsabila Putri",
        2021,
        "Jurnal Fiktif Kolaborasi",
        "doaj_mismatch",
    ),
)

REFERENCE_DEMO_CASES = ("ref-01", "ref-09", "ref-10", "ref-13", "ref-15", "ref-19")

MISMATCH_TITLE = "Artikel Lain Tanpa Kaitan dengan Usulan"
MISMATCH_AUTHOR = "Penulis Lain"
MISMATCH_JOURNAL = "Jurnal Fiktif Tidak Terkait"
MISMATCH_YEAR = 2015


def reference_doi(case_id: str) -> str:
    """DOI sintetis stabil dari id kasus."""
    return f"10.1234/{case_id.replace('-', '.')}"


def reference_record(case: tuple[str, str, str, int, str, str]) -> dict[str, object]:
    case_id, title, authors, year, journal, scenario = case
    doi = reference_doi(case_id)
    raw_text = f"{authors} ({year}). {title}. {journal}, 8(1), 33-49. https://doi.org/{doi}"
    return {
        "id": case_id,
        "raw_text": raw_text,
        "doi": doi,
        "title": title,
        "authors": authors,
        "year": year,
        "journal": journal,
        "scenario": scenario,
    }


def reference_crossref_body(
    record: dict[str, object],
    *,
    found: bool,
    retracted: bool = False,
    mismatch: bool = False,
) -> dict[str, object]:
    if not found:
        return {
            "status": "error",
            "message-type": "work",
            "message": "Resource not found.",
        }
    surname = str(record["authors"]).split()[-1]
    given = " ".join(str(record["authors"]).split()[:-1]) or "Penulis"
    message: dict[str, object] = {
        "DOI": record["doi"],
        "type": "journal-article",
        "title": [MISMATCH_TITLE if mismatch else record["title"]],
        "container-title": [MISMATCH_JOURNAL if mismatch else record["journal"]],
        "author": [
            {
                "given": MISMATCH_AUTHOR.split()[0] if mismatch else given,
                "family": MISMATCH_AUTHOR.split()[-1] if mismatch else surname,
            }
        ],
        "issued": {"date-parts": [[MISMATCH_YEAR if mismatch else record["year"], 1, 1]]},
        "publisher": "Penerbit Fiktif",
        "update-to": [],
        "updated-by": [],
    }
    if retracted:
        message["updated-by"] = [
            {
                "type": "retraction",
                "DOI": f"{record['doi']}.retraction",
                "updated": "2023-04-01T00:00:00Z",
            }
        ]
    return {"status": "ok", "message-type": "work", "message-version": "1.0.0", "message": message}


def reference_openalex_body(
    record: dict[str, object],
    *,
    found: bool,
    mismatch: bool = False,
) -> dict[str, object]:
    if not found:
        return {"meta": {"count": 0, "page": 1, "per_page": 1}, "results": []}
    return {
        "meta": {"count": 1, "page": 1, "per_page": 1},
        "results": [
            {
                "id": f"https://openalex.org/W{str(record['id']).split('-')[1]}000",
                "doi": f"https://doi.org/{record['doi']}",
                "title": MISMATCH_TITLE if mismatch else record["title"],
                "publication_year": MISMATCH_YEAR if mismatch else record["year"],
                "type": "article",
                "is_retracted": False,
                "authorships": [
                    {
                        "author": {
                            "display_name": MISMATCH_AUTHOR if mismatch else record["authors"]
                        }
                    }
                ],
                "primary_location": {
                    "source": {
                        "display_name": MISMATCH_JOURNAL if mismatch else record["journal"],
                        "issn_l": "0000-0000",
                    }
                },
            }
        ],
    }


def reference_doaj_body(
    record: dict[str, object],
    *,
    found: bool,
    mismatch: bool = False,
) -> dict[str, object]:
    if not found:
        return {"total": 0, "page": 1, "pageSize": 0, "results": []}
    return {
        "total": 1,
        "page": 1,
        "pageSize": 1,
        "results": [
            {
                "id": str(record["id"]).replace("-", ""),
                "bibjson": {
                    "title": MISMATCH_TITLE if mismatch else record["title"],
                    "year": str(MISMATCH_YEAR if mismatch else record["year"]),
                    "author": [{"name": MISMATCH_AUTHOR if mismatch else record["authors"]}],
                    "journal": {
                        "title": MISMATCH_JOURNAL if mismatch else record["journal"],
                        "publisher": "Penerbit Fiktif",
                    },
                    "identifier": [{"type": "doi", "id": record["doi"]}],
                    "license": [{"type": "CC BY", "url": "https://contoh.invalid/lisensi"}],
                },
            }
        ],
    }


def reference_attempt(source: str, found: bool, status: int) -> dict[str, object]:
    return {
        "source": source,
        "found": found,
        "http_status": status,
        "error_code": None,
    }


def mismatch_candidate() -> dict[str, object]:
    """Metadata artikel lain yang dipakai ketiga kasus ketidakcocokan."""
    return {
        "title": MISMATCH_TITLE,
        "authors": [MISMATCH_AUTHOR],
        "year": MISMATCH_YEAR,
        "journal": MISMATCH_JOURNAL,
    }


def reference_expected(record: dict[str, object]) -> dict[str, object]:
    """Harapan hasil rantai untuk satu skenario, ditulis sebagai oracle uji."""
    scenario = record["scenario"]
    crossref_found = scenario in {"crossref", "retracted", "mismatch"}
    crossref_attempt = reference_attempt("crossref", crossref_found, 200 if crossref_found else 404)
    match = {"title": 1.0, "authors": 1.0, "journal": 1.0, "year_match": True}
    if scenario == "crossref":
        return {
            "crossref_only": "verified",
            "chain": "verified",
            "verified_via": "crossref",
            "metadata_match": match,
            "attempts": [crossref_attempt],
        }
    if scenario == "retracted":
        return {
            "crossref_only": "problem",
            "chain": "problem",
            "verified_via": "crossref",
            "metadata_match": match,
            "attempts": [crossref_attempt],
        }
    if scenario in {"mismatch", "openalex_mismatch", "doaj_mismatch"}:
        attempts = [crossref_attempt]
        if scenario == "openalex_mismatch":
            attempts.append(reference_attempt("openalex", True, 200))
        if scenario == "doaj_mismatch":
            attempts.append(reference_attempt("openalex", False, 200))
            attempts.append(reference_attempt("doaj", True, 200))
        return {
            "crossref_only": "review",
            "chain": "review",
            "verified_via": None,
            "metadata_match": None,
            "candidate": mismatch_candidate(),
            "attempts": attempts,
        }

    attempts = [crossref_attempt]
    if scenario in {"openalex", "doaj", "missing"}:
        attempts.append(reference_attempt("openalex", scenario == "openalex", 200))
    if scenario in {"doaj", "missing"}:
        attempts.append(reference_attempt("doaj", scenario == "doaj", 200))
    if scenario in {"openalex", "doaj"}:
        return {
            "crossref_only": "review",
            "chain": "verified",
            "verified_via": scenario,
            "metadata_match": match,
            "attempts": attempts,
        }
    return {
        "crossref_only": "review",
        "chain": "review",
        "verified_via": None,
        "metadata_match": None,
        "attempts": attempts,
    }


def reference_responses(record: dict[str, object]) -> dict[str, object]:
    scenario = record["scenario"]
    return {
        "crossref": {
            "status": 200 if scenario in {"crossref", "retracted", "mismatch"} else 404,
            "body": reference_crossref_body(
                record,
                found=scenario in {"crossref", "retracted", "mismatch"},
                retracted=scenario == "retracted",
                mismatch=scenario == "mismatch",
            ),
        },
        "openalex": {
            "status": 200,
            "body": reference_openalex_body(
                record,
                found=scenario in {"openalex", "openalex_mismatch"},
                mismatch=scenario == "openalex_mismatch",
            ),
        },
        "doaj": {
            "status": 200,
            "body": reference_doaj_body(
                record,
                found=scenario in {"doaj", "doaj_mismatch"},
                mismatch=scenario == "doaj_mismatch",
            ),
        },
    }


def write_reference_cases() -> tuple[list[dict[str, object]], dict[str, object]]:
    """Tulis rekaman respons tiga sumber dan kembalikan entri manifest."""
    records = [reference_record(case) for case in REFERENCE_CASES]
    payload = {
        "synthetic": True,
        "generated_by": "scripts/generate_fixtures.py",
        "cases": {str(record["id"]): reference_responses(record) for record in records},
    }
    REFERENCE_RESPONSES_PATH.parent.mkdir(parents=True, exist_ok=True)
    REFERENCE_RESPONSES_PATH.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    entries = [{**record, "expected": reference_expected(record)} for record in records]
    return entries, {
        "path": REFERENCE_RESPONSES_PATH.relative_to(FIXTURES).as_posix(),
        "sha256": digest(REFERENCE_RESPONSES_PATH),
    }


PKM_CLEAN_PARAGRAPHS = [
    ("title", "Pemberdayaan Komunitas Pesisir melalui Pengolahan Hasil Laut"),
    ("h2", "Identitas Program"),
    (
        "body",
        "Program pengabdian ini bermitra dengan kelompok nelayan pesisir untuk "
        "meningkatkan nilai tambah hasil tangkapan melalui pengolahan sederhana. "
        "Kegiatan dirancang bersama mitra dan melibatkan mahasiswa sebagai pendamping.",
    ),
    ("h2", "Analisis Situasi"),
    (
        "body",
        "Kajian awal menunjukkan kebutuhan pendampingan pengolahan hasil laut "
        "(Santoso, 2021). Mitra menghadapi keterbatasan wadah dan pencatatan mutu.",
    ),
    ("h2", "Metode Pelaksanaan"),
    (
        "body",
        "Pelatihan dilakukan dalam tiga tahap: penyiapan bahan, praktik pengolahan, "
        "dan pendampingan pencatatan mutu. Evaluasi memakai lembar observasi mitra.",
    ),
    ("h2", "Rencana Kegiatan"),
    ("body", "Pelaksanaan direncanakan 8 bulan sejak penandatanganan kontrak."),
    ("body", "Tim terdiri atas 4 orang."),
    ("h2", "Rencana Anggaran"),
    ("body", "Total anggaran yang diajukan Rp45.000.000."),
    ("body", "Bahan habis pakai: Rp20.000.000"),
    ("body", "Perjalanan dinas: Rp15.000.000"),
    ("body", "Pelatihan mitra: Rp10.000.000"),
    ("body", "Surat Kesediaan Mitra telah ditandatangani oleh ketua kelompok."),
    ("body", "Persetujuan Mitra tercatat dalam lampiran administrasi program."),
    ("h2", "Daftar Pustaka"),
    (
        "ref",
        "Santoso, B. (2021). Perencanaan Biaya Program Pangan. "
        "Jurnal Fiktif Kebijakan, 8(1), 33-49.",
    ),
]

PENDIDIKAN_CLEAN_PARAGRAPHS = [
    ("title", "Pengembangan Modul Literasi Numerasi Berbasis Proyek di Sekolah Menengah"),
    ("h2", "Identitas Mata Kuliah"),
    (
        "body",
        "Mata kuliah ini membahas perancangan pembelajaran literasi numerasi berbasis "
        "proyek untuk jenjang sekolah menengah. Beban kegiatan terbagi merata pada "
        "lima pertemuan dan satu asesmen akhir proyek.",
    ),
    ("h2", "CPMK"),
    ("body", "CPMK 1: Mahasiswa mampu menganalisis data numerasi kontekstual."),
    ("body", "CPMK 2: Mahasiswa mampu merancang asesmen proyek literasi numerasi."),
    ("h2", "Modul"),
    (
        "body",
        "Modul disusun dalam lima pertemuan berbasis proyek dengan lembar kerja "
        "dan panduan fasilitator untuk setiap pertemuan.",
    ),
    ("h2", "Asesmen"),
    (
        "body",
        "Asesmen memakai rubrik proyek, penilaian formatif mingguan, dan umpan balik "
        "tertulis dari dosen pengampu.",
    ),
    ("body", "Total anggaran yang diajukan Rp36.000.000."),
    ("body", "Bahan ajar: Rp16.000.000"),
    ("body", "Pelatihan guru: Rp12.000.000"),
    ("body", "Publikasi modul: Rp8.000.000"),
    ("body", "Durasi pelaksanaan 6 bulan."),
    ("body", "Tim terdiri atas 4 orang."),
]

PENELITIAN_CLEAN_PARAGRAPHS = [
    ("title", "Analisis Kesiapan Logistik Pangan Pesisir Berbasis Data Terbuka"),
    ("h2", "Abstrak"),
    (
        "body",
        "Penelitian ini memetakan kesiapan logistik pangan komunitas pesisir dengan "
        "data terbuka. Pendekatan memakai survei lapangan dan analisis deskriptif.",
    ),
    ("h2", "1. Latar Belakang"),
    (
        "body",
        "Ketahanan pangan pesisir memerlukan perencanaan biaya yang teliti "
        "(Santoso, 2021). Kajian sebelumnya menekankan pentingnya data pengeluaran.",
    ),
    ("h2", "Daftar Pustaka"),
    (
        "ref",
        "Santoso, B. (2021). Perencanaan Biaya Program Pangan. "
        "Jurnal Fiktif Kebijakan, 8(1), 33-49.",
    ),
]

TYPE_DRAFTS_SPEC: tuple[dict[str, object], ...] = (
    {
        "path": "drafts/penelitian/penelitian01_bersih.docx",
        "type": "penelitian",
        "variant": "bersih",
        "paragraphs": PENELITIAN_CLEAN_PARAGRAPHS,
        "margins": {"top": 2268, "right": 1701, "bottom": 1701, "left": 2268},
    },
    {
        "path": "drafts/penelitian/penelitian02_margin.docx",
        "type": "penelitian",
        "variant": "margin",
        "paragraphs": PENELITIAN_CLEAN_PARAGRAPHS,
        "margins": {"top": 2268, "right": 1701, "bottom": 1701, "left": 1417},
    },
    {
        "path": "drafts/penelitian/penelitian03_sitasi.docx",
        "type": "penelitian",
        "variant": "sitasi",
        "paragraphs": [
            ("title", "Analisis Kesiapan Logistik Pangan Pesisir Berbasis Data Terbuka"),
            ("h2", "Latar Belakang"),
            ("body", "Kajian sebelumnya belum memuat rujukan lengkap (Hidayat, 2019)."),
            ("h2", "Daftar Pustaka"),
            (
                "ref",
                "Rahmawati, S. (2020). Pola Pengeluaran Rumah Tangga Pesisir. "
                "Jurnal Fiktif Ekonomi, 12(2), 101-118.",
            ),
        ],
        "margins": {"top": 2268, "right": 1701, "bottom": 1701, "left": 2268},
    },
    {
        "path": "drafts/pengabdian/pkm01_bersih.docx",
        "type": "pengabdian",
        "variant": "bersih",
        "paragraphs": PKM_CLEAN_PARAGRAPHS,
        "margins": {"top": 2268, "right": 1701, "bottom": 1701, "left": 2268},
    },
    {
        "path": "drafts/pengabdian/pkm02_anggaran_melebihi.docx",
        "type": "pengabdian",
        "variant": "anggaran_melebihi",
        "paragraphs": [
            ("body", "Total anggaran yang diajukan Rp65.000.000.")
            if text.startswith("Total anggaran")
            else ("body", "Bahan habis pakai: Rp30.000.000")
            if text.startswith("Bahan habis pakai")
            else ("body", "Perjalanan dinas: Rp20.000.000")
            if text.startswith("Perjalanan dinas")
            else ("body", "Pelatihan mitra: Rp15.000.000")
            if text.startswith("Pelatihan mitra")
            else (kind, text)
            for kind, text in PKM_CLEAN_PARAGRAPHS
        ],
        "margins": {"top": 2268, "right": 1701, "bottom": 1701, "left": 2268},
    },
    {
        "path": "drafts/pengabdian/pkm03_struktur_mitra.docx",
        "type": "pengabdian",
        "variant": "struktur_mitra",
        "paragraphs": [
            (kind, text)
            for kind, text in PKM_CLEAN_PARAGRAPHS
            if text != "Rencana Kegiatan"
            and not text.startswith("Pelaksanaan direncanakan")
            and not text.startswith("Surat Kesediaan")
            and not text.startswith("Persetujuan Mitra")
        ],
        "margins": {"top": 2268, "right": 1701, "bottom": 1701, "left": 2268},
    },
    {
        "path": "drafts/pendidikan/pend01_bersih.docx",
        "type": "pendidikan",
        "variant": "bersih",
        "paragraphs": PENDIDIKAN_CLEAN_PARAGRAPHS,
        "margins": {"top": 1701, "right": 1701, "bottom": 1701, "left": 2268},
    },
    {
        "path": "drafts/pendidikan/pend02_margin.docx",
        "type": "pendidikan",
        "variant": "margin",
        "paragraphs": PENDIDIKAN_CLEAN_PARAGRAPHS,
        "margins": {"top": 1701, "right": 1701, "bottom": 1701, "left": 1417},
    },
    {
        "path": "drafts/pendidikan/pend03_cpmk_kosong.docx",
        "type": "pendidikan",
        "variant": "cpmk_kosong",
        "paragraphs": [
            ("title", "Panduan Literasi Numerasi Berbasis Proyek di Sekolah Menengah"),
            ("h2", "Identitas Mata Kuliah"),
            (
                "body",
                "Mata kuliah ini membahas perancangan pembelajaran literasi numerasi "
                "untuk jenjang sekolah menengah dengan beban kegiatan terbagi merata.",
            ),
            ("body", "Total anggaran yang diajukan Rp36.000.000."),
            ("body", "Bahan panduan: Rp16.000.000"),
            ("body", "Pelatihan guru: Rp12.000.000"),
            ("body", "Publikasi panduan: Rp8.000.000"),
            ("body", "Durasi pelaksanaan 6 bulan."),
            ("body", "Tim terdiri atas 4 orang."),
        ],
        "margins": {"top": 1701, "right": 1701, "bottom": 1701, "left": 2268},
    },
)


def _type_docx_xml(
    paragraphs: list[tuple[str, str]],
    margins: dict[str, int],
) -> str:
    """Bangun XML DOCX sederhana untuk draf uji tiga jenis proposal."""
    style = {"font": "Times New Roman", "sz": 24, "spacing": 360}
    body = [docx_block(kind, text, style) for kind, text in paragraphs]
    body.append(docx_section_properties(margins))
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<w:body>" + "".join(body) + "</w:body></w:document>"
    )


def write_type_drafts() -> list[dict[str, object]]:
    """Tulis tiga draf uji untuk tiap jenis proposal dan kembalikan entri manifest."""
    records: list[dict[str, object]] = []
    for spec in TYPE_DRAFTS_SPEC:
        target = FIXTURES / str(spec["path"])
        xml = _type_docx_xml(
            list(spec["paragraphs"]),  # type: ignore[arg-type]
            dict(spec["margins"]),  # type: ignore[arg-type]
        )
        write_docx(target, xml)
        records.append(
            {
                "path": str(spec["path"]),
                "proposal_type": str(spec["type"]),
                "variant": str(spec["variant"]),
                "sha256": digest(target),
            }
        )
    return records


def main() -> int:
    pages = build_guide(GUIDE_PATH)
    draft = build_draft(DRAFT_PATH)
    format_case_records = write_format_cases()
    pdf_case_records = write_pdf_cases()
    citation_records, citation_smoke = write_citation_cases()
    number_records, number_smoke = write_number_cases()
    reference_records, reference_responses = write_reference_cases()
    type_draft_records = write_type_drafts()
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
            "rule_table": {
                "page": pages,
                "headers": list(GUIDE_RULE_HEADERS),
                "rules": [
                    {
                        "code": code,
                        "title": title,
                        "requirement": title,
                        "category": category,
                        "check_method": method,
                        "severity": severity,
                        "guide_page": pages,
                        "params": json.loads(params),
                    }
                    for code, title, category, method, severity, params in GUIDE_RULE_ROWS
                ],
            },
        },
        "draft": {
            "path": DRAFT_PATH.relative_to(FIXTURES).as_posix(),
            "sha256": digest(DRAFT_PATH),
            **draft,
        },
        "format_cases": format_case_records,
        "pdf_cases": pdf_case_records,
        "citation_cases": citation_records,
        "citation_pdf_smoke": citation_smoke,
        "number_cases": number_records,
        "number_pdf_smoke": number_smoke,
        "reference_cases": reference_records,
        "reference_demo": list(REFERENCE_DEMO_CASES),
        "reference_responses": reference_responses,
        "type_drafts": type_draft_records,
        "api": api_records,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"panduan : {GUIDE_PATH.relative_to(ROOT)} ({pages} halaman)")
    print(f"draf    : {DRAFT_PATH.relative_to(ROOT)} ({len(draft['sections'])} bagian)")
    print(f"kasus   : {len(format_case_records)} draf docx di fixtures/drafts/format_cases/")
    print(f"pdf     : {len(pdf_case_records)} draf pdf di fixtures/drafts/format_cases/")
    print(f"sitasi  : {len(citation_records)} draf docx + 1 pdf di fixtures/drafts/check_cases/")
    print(f"angka   : {len(number_records)} draf docx + 1 pdf di fixtures/drafts/check_cases/")
    print(f"jenis   : {len(type_draft_records)} draf docx di fixtures/drafts/<jenis>/")
    print(f"referensi: {len(reference_records)} kasus rantai fallback di fixtures/api/references/")
    print(f"rekaman : {len(api_records)} berkas di fixtures/api/")
    print(f"manifest: {MANIFEST_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
