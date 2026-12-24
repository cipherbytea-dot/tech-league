"""Prompt perencanaan kerja berbasis ``goal`` (Tugas 1 Fase 3)."""

from __future__ import annotations

from collections.abc import Sequence

from app.tools import ToolCatalogEntry

PLAN_SYSTEM_PROMPT = (
    "Anda menyusun rencana kerja pemeriksaan proposal penelitian. "
    "Anda hanya memilih dan mengurutkan langkah dari katalog alat yang diberikan. "
    'Balas hanya satu objek JSON dengan bentuk {"steps": [{"action": "...", '
    '"label": "...", "reason": "...", "estimated_ms": 1000}], "notes": "..."} '
    "tanpa teks lain. "
    "Setiap action wajib nama alat dari katalog atau final_approval. "
    "label memakai bahasa Indonesia, maksimum 80 karakter. "
    "reason maksimum 2 kalimat yang menjelaskan alasan langkah dipilih, "
    "tanpa mengutip isi proposal. "
    "estimated_ms opsional berupa bilangan bulat >= 0 dalam milidetik. "
    "Hormati dependensi keras: read_document sebelum measure_format, "
    "check_compliance, crosscheck_citations, dan check_numbers; "
    "build_checklist sebelum check_compliance; query_crossref, query_openalex, "
    "query_doaj, dan find_replacement hanya bila draf memuat daftar pustaka; "
    "write_revision hanya setelah final_approval; send_package terakhir."
)


def _format_properties(entry: ToolCatalogEntry) -> str:
    properties = ["deterministik" if entry.deterministic else "tidak deterministik"]
    properties.append("jaringan" if entry.network else "tanpa jaringan")
    if entry.file_access == "baca":
        properties.append("baca berkas")
    elif entry.file_access == "tulis":
        properties.append("tulis berkas")
    return ", ".join(properties)


def _format_catalog(catalog: Sequence[ToolCatalogEntry]) -> str:
    lines = [
        f"- {entry.name} ({entry.label}): {entry.description} Sifat: {_format_properties(entry)}."
        for entry in catalog
    ]
    lines.append(
        "- final_approval (Persetujuan Final): gerbang manusia sebelum revisi dan pengiriman."
    )
    return "\n".join(lines)


def build_plan_prompt(
    *,
    goal: str,
    proposal_type: str,
    draft_format: str,
    deadline_wib: str,
    ruleset_summary: str,
    tool_catalog: Sequence[ToolCatalogEntry],
    has_references: bool,
) -> str:
    """Susun prompt perencanaan dengan konteks proyek dan katalog alat."""
    references_text = "ada" if has_references else "tidak ada"
    return (
        "Susun rencana kerja pemeriksaan untuk konteks berikut.\n"
        f"Goal pengguna: {goal}\n"
        f"Jenis proposal: {proposal_type}\n"
        f"Format draf: {draft_format}\n"
        f"Tenggat (WIB): {deadline_wib}\n"
        f"Ringkasan ruleset: {ruleset_summary}\n"
        f"Pustaka terdeteksi pada draf: {references_text}\n"
        "Katalog alat:\n"
        f"{_format_catalog(tool_catalog)}\n"
        "Pilih hanya langkah yang relevan dengan goal pengguna, lalu kembalikan JSON."
    )
