"""Alat agen Telisik. Satu berkas per alat, sesuai `AGENTS.md` §3."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolCatalogEntry:
    """Satu entri katalog alat untuk prompt perencanaan dan validasi."""

    name: str
    label: str
    description: str
    deterministic: bool
    network: bool
    file_access: str | None = None


TOOL_CATALOG: tuple[ToolCatalogEntry, ...] = (
    ToolCatalogEntry(
        name="read_document",
        label="Membaca dokumen",
        description="Membaca isi dan struktur dokumen proposal.",
        deterministic=True,
        network=False,
        file_access="baca",
    ),
    ToolCatalogEntry(
        name="measure_format",
        label="Mengukur format",
        description="Mengukur margin, huruf, dan spasi naskah.",
        deterministic=True,
        network=False,
        file_access="baca",
    ),
    ToolCatalogEntry(
        name="build_checklist",
        label="Menyusun daftar periksa",
        description="Menyusun daftar periksa aturan dari panduan.",
        deterministic=False,
        network=False,
        file_access="baca",
    ),
    ToolCatalogEntry(
        name="check_compliance",
        label="Memeriksa kepatuhan",
        description="Memeriksa kepatuhan format terhadap aturan panduan.",
        deterministic=True,
        network=False,
    ),
    ToolCatalogEntry(
        name="crosscheck_citations",
        label="Lintas-cek sitasi",
        description="Melintas-cek kutipan dan daftar pustaka dua arah.",
        deterministic=True,
        network=False,
    ),
    ToolCatalogEntry(
        name="check_numbers",
        label="Memeriksa konsistensi angka",
        description="Memeriksa konsistensi angka di dalam proposal.",
        deterministic=True,
        network=False,
    ),
    ToolCatalogEntry(
        name="query_crossref",
        label="Menanyakan Crossref",
        description="Mencari metadata pustaka melalui Crossref.",
        deterministic=False,
        network=True,
    ),
    ToolCatalogEntry(
        name="query_openalex",
        label="Menanyakan OpenAlex",
        description="Mencari metadata pustaka melalui OpenAlex.",
        deterministic=False,
        network=True,
    ),
    ToolCatalogEntry(
        name="query_doaj",
        label="Menanyakan DOAJ",
        description="Mencari metadata pustaka melalui DOAJ.",
        deterministic=False,
        network=True,
    ),
    ToolCatalogEntry(
        name="find_replacement",
        label="Mencari pengganti terverifikasi",
        description="Mencari kandidat pengganti terverifikasi untuk pustaka bermasalah.",
        deterministic=False,
        network=True,
    ),
    ToolCatalogEntry(
        name="write_revision",
        label="Menulis revisi",
        description="Menulis berkas revisi baru tanpa menimpa berkas asli.",
        deterministic=True,
        network=False,
        file_access="tulis",
    ),
    ToolCatalogEntry(
        name="send_package",
        label="Mengirim paket",
        description="Mengirim paket final ke kotak uji tim.",
        deterministic=False,
        network=True,
    ),
)

TOOL_NAMES: frozenset[str] = frozenset(entry.name for entry in TOOL_CATALOG)
