"""Meta alat untuk label panel pelacakan. Tanpa autentikasi, cache 1 jam."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response

router = APIRouter(prefix="/meta", tags=["meta"])

DEFAULT_LLM_HEALTH: dict[str, Any] = {
    "configured": False,
    "reachable": None,
    "last_error": None,
    "checked_at": None,
}

TOOLS: tuple[dict[str, Any], ...] = (
    {
        "name": "read_document",
        "label": "Membaca dokumen",
        "category": "baca_berkas",
        "deterministic": True,
        "external": False,
    },
    {
        "name": "measure_format",
        "label": "Mengukur format",
        "category": "baca_berkas",
        "deterministic": True,
        "external": False,
    },
    {
        "name": "build_checklist",
        "label": "Menyusun daftar periksa",
        "category": "internal",
        "deterministic": False,
        "external": False,
    },
    {
        "name": "check_compliance",
        "label": "Memeriksa kepatuhan",
        "category": "internal",
        "deterministic": True,
        "external": False,
    },
    {
        "name": "crosscheck_citations",
        "label": "Lintas-cek sitasi",
        "category": "internal",
        "deterministic": True,
        "external": False,
    },
    {
        "name": "check_numbers",
        "label": "Memeriksa konsistensi angka",
        "category": "internal",
        "deterministic": True,
        "external": False,
    },
    {
        "name": "query_crossref",
        "label": "Menanyakan Crossref",
        "category": "api_eksternal",
        "deterministic": False,
        "external": True,
    },
    {
        "name": "query_openalex",
        "label": "Menanyakan OpenAlex",
        "category": "api_eksternal",
        "deterministic": False,
        "external": True,
    },
    {
        "name": "query_doaj",
        "label": "Menanyakan DOAJ",
        "category": "api_eksternal",
        "deterministic": False,
        "external": True,
    },
    {
        "name": "find_replacement",
        "label": "Mencari pengganti terverifikasi",
        "category": "api_eksternal",
        "deterministic": False,
        "external": True,
    },
    {
        "name": "write_revision",
        "label": "Menulis revisi",
        "category": "tulis_berkas",
        "deterministic": True,
        "external": False,
    },
    {
        "name": "send_package",
        "label": "Mengirim paket",
        "category": "webhook",
        "deterministic": False,
        "external": True,
    },
)


@router.get("/tools")
async def list_tools(response: Response) -> dict[str, Any]:
    """Daftar dua belas alat kanonik untuk label dan ikon panel."""
    response.headers["Cache-Control"] = "public, max-age=3600"
    return {"items": list(TOOLS)}


@router.get("/llm")
async def llm_status(request: Request, response: Response) -> dict[str, Any]:
    """Status health-check model AI terakhir; dinamis sehingga tanpa cache."""
    response.headers["Cache-Control"] = "no-store"
    health = getattr(request.app.state, "llm_health", None)
    if not isinstance(health, dict):
        health = dict(DEFAULT_LLM_HEALTH)
    return {"llm": health}
