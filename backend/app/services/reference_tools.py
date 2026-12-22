"""Adaptor alat metadata §6.7–6.9 ke antarmuka ``MetadataClient`` rantai §5.8.

Alat tetap menjadi satu-satunya pemanggil klien jaringan: adaptor hanya membuka
amplop §6.0 dan memetakan galat ke ``UpstreamError`` agar pencatatan percobaan
di ``verify_reference`` seragam. Tidak ada jaringan di dalam modul ini.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from functools import partial
from typing import Any

from app.db.models import VerifiedVia
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.http import UPSTREAM_UNAVAILABLE, UpstreamError
from app.services.openalex import OpenAlexClient
from app.tools.query_crossref import query_crossref
from app.tools.query_doaj import query_doaj
from app.tools.query_openalex import query_openalex

ToolRunner = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class ToolSourceClient:
    """Panggil alat ``query_*`` lewat amplop §6.0 sebagai klien metadata."""

    def __init__(self, tool_name: str, runner: ToolRunner) -> None:
        self._tool_name = tool_name
        self._runner = runner

    async def query(self, **kwargs: Any) -> dict[str, Any]:
        envelope = await self._runner(kwargs)
        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            raise UpstreamError(
                str(error.get("code") or UPSTREAM_UNAVAILABLE),
                str(error.get("message") or f"Alat {self._tool_name} gagal."),
                retryable=bool(error.get("retryable")),
            )
        data = envelope.get("data")
        return dict(data) if isinstance(data, dict) else {}


def build_source_clients(
    *,
    crossref: CrossrefClient,
    openalex: OpenAlexClient,
    doaj: DoajClient,
) -> dict[VerifiedVia, ToolSourceClient]:
    """Rakit tiga adaptor yang tertaut ke klien masing-masing sumber."""
    return {
        VerifiedVia.CROSSREF: ToolSourceClient(
            "query_crossref",
            partial(query_crossref, client=crossref),
        ),
        VerifiedVia.OPENALEX: ToolSourceClient(
            "query_openalex",
            partial(query_openalex, client=openalex),
        ),
        VerifiedVia.DOAJ: ToolSourceClient(
            "query_doaj",
            partial(query_doaj, client=doaj),
        ),
    }


__all__ = ["ToolRunner", "ToolSourceClient", "build_source_clients"]
