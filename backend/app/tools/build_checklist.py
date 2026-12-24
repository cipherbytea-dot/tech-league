"""Alat `build_checklist`: pilih atau bangun pustaka aturan.

Aturan disimpan per skema/lembaga/tahun. Panggilan berikutnya memakai ruleset
tersimpan dan melewati ekstraksi panduan; ``force_refresh`` membangun versi
baru. Kontrak input/keluaran ada di ``docs/KONTRAK_API.md`` §6.3.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Document,
    DocumentKind,
    ExtractionStrategy,
    ProposalType,
    Ruleset,
    RulesetStatus,
)
from app.services.rulesets import (
    RuleExtractionProvider,
    extract_rules,
    find_cached_ruleset,
    load_rules,
    rule_payload,
    ruleset_payload,
    store_ruleset,
)
from app.services.storage import resolve_storage_path
from app.tools.envelope import (
    DOCUMENT_NOT_FOUND,
    INTERNAL,
    INVALID_INPUT,
    RULESET_NOT_FOUND,
    ToolError,
    failure,
    success,
)

TOOL_NAME = "build_checklist"
DocumentResolver = Callable[[Document], Path]


def _default_resolver(document: Document) -> Path:
    """Petakan ``storage_key`` relatif ke penyimpanan lokal; jalur absolut dipakai apa adanya."""
    return resolve_storage_path(document.storage_key)


def _required_text(payload: dict[str, Any], key: str, maximum: int) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ToolError(INVALID_INPUT, f"{key} wajib berupa teks tidak kosong.")
    cleaned = value.strip()
    if len(cleaned) > maximum:
        raise ToolError(INVALID_INPUT, f"{key} maksimum {maximum} karakter.")
    return cleaned


def _optional_text(payload: dict[str, Any], key: str, maximum: int) -> str:
    value = payload.get(key, "")
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ToolError(INVALID_INPUT, f"{key} wajib berupa teks.")
    cleaned = value.strip()
    if len(cleaned) > maximum:
        raise ToolError(INVALID_INPUT, f"{key} maksimum {maximum} karakter.")
    return cleaned


def _required_year(payload: dict[str, Any]) -> int:
    value = payload.get("year")
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolError(INVALID_INPUT, "year wajib berupa bilangan bulat.")
    if not 2000 <= value <= 2100:
        raise ToolError(INVALID_INPUT, "year harus di antara 2000 dan 2100.")
    return value


def _guide_id(payload: dict[str, Any]) -> uuid.UUID | None:
    value = payload.get("guide_document_id")
    if value is None:
        return None
    try:
        return uuid.UUID(str(value))
    except ValueError as error:
        raise ToolError(
            INVALID_INPUT,
            "guide_document_id wajib berupa UUID yang valid.",
        ) from error


def _force_refresh(payload: dict[str, Any]) -> bool:
    value = payload.get("force_refresh", False)
    if not isinstance(value, bool):
        raise ToolError(INVALID_INPUT, "force_refresh wajib berupa boolean.")
    return value


def _proposal_type(payload: dict[str, Any]) -> ProposalType:
    value = payload.get("proposal_type", ProposalType.PENELITIAN.value)
    if value is None:
        return ProposalType.PENELITIAN
    if not isinstance(value, str):
        raise ToolError(INVALID_INPUT, "proposal_type wajib berupa teks.")
    try:
        return ProposalType(value.strip().lower())
    except ValueError as error:
        allowed = ", ".join(item.value for item in ProposalType)
        raise ToolError(
            INVALID_INPUT,
            f"proposal_type wajib salah satu dari: {allowed}.",
        ) from error


def _cache_strategy(ruleset: Ruleset) -> ExtractionStrategy:
    """Ruleset tanpa sumber panduan berasal dari pustaka; lainnya dari cache."""
    if ruleset.source_document_id is None:
        return ExtractionStrategy.LIBRARY
    return ExtractionStrategy.CACHED


async def _cached_result(
    session: AsyncSession,
    ruleset: Ruleset,
    started: float,
) -> dict[str, Any]:
    rules = await load_rules(session, ruleset.id)
    needs_review = ruleset.status == RulesetStatus.DRAFT
    return success(
        TOOL_NAME,
        {
            "ruleset": ruleset_payload(
                ruleset,
                cache_hit=True,
                strategy=_cache_strategy(ruleset),
            ),
            "rules": [rule_payload(rule) for rule in rules],
            "needs_human_review": needs_review,
            "warnings": list(ruleset.warnings),
        },
        started,
        cached=True,
    )


async def _guide_document(
    session: AsyncSession,
    guide_id: uuid.UUID,
) -> Document:
    document = await session.get(Document, guide_id)
    if document is None:
        raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen panduan tidak ditemukan.")
    if document.kind != DocumentKind.GUIDE:
        raise ToolError(INVALID_INPUT, "guide_document_id wajib menunjuk dokumen guide.")
    return document


async def build_checklist(
    session: AsyncSession,
    payload: dict[str, Any],
    *,
    resolve_guide: DocumentResolver | None = None,
    provider: RuleExtractionProvider | None = None,
) -> dict[str, Any]:
    """Pilih ruleset tersimpan atau bangun baru dari panduan.

    ``resolve_guide`` memetakan baris dokumen ke berkas nyata. ``provider``
    opsional hanya dipakai bila panduan tidak memuat tabel aturan.
    """
    started = time.perf_counter()
    resolver = resolve_guide or _default_resolver
    try:
        scheme_code = _optional_text(payload, "scheme_code", 50)
        institution = _required_text(payload, "institution", 160)
        year = _required_year(payload)
        proposal_type = _proposal_type(payload)
        guide_id = _guide_id(payload)
        force_refresh = _force_refresh(payload)

        if not force_refresh:
            cached = await find_cached_ruleset(
                session,
                scheme_code=scheme_code,
                institution=institution,
                year=year,
                proposal_type=proposal_type,
            )
            if cached is not None:
                return await _cached_result(session, cached, started)

        if guide_id is None:
            raise ToolError(
                RULESET_NOT_FOUND,
                "Pustaka aturan belum tersedia; unggah panduan untuk membangunnya.",
            )
        document = await _guide_document(session, guide_id)
        path = resolver(document)
        if not path.is_file():
            raise ToolError(DOCUMENT_NOT_FOUND, "Berkas panduan tidak ditemukan.")
        outcome = await extract_rules(path, provider=provider)
        ruleset = await store_ruleset(
            session,
            scheme_code=scheme_code,
            institution=institution,
            year=year,
            proposal_type=proposal_type,
            guide_document_id=document.id,
            outcome=outcome,
            force_refresh=force_refresh,
        )
        rules = await load_rules(session, ruleset.id)
        await session.commit()
        return success(
            TOOL_NAME,
            {
                "ruleset": ruleset_payload(
                    ruleset,
                    cache_hit=False,
                    strategy=outcome.strategy,
                ),
                "rules": [rule_payload(rule) for rule in rules],
                "needs_human_review": outcome.needs_human_review,
                "warnings": outcome.warnings,
            },
            started,
        )
    except ToolError as error:
        await session.rollback()
        return failure(TOOL_NAME, error, started)
    except Exception:
        await session.rollback()
        return failure(
            TOOL_NAME,
            ToolError(INTERNAL, "Penyusunan pustaka aturan gagal."),
            started,
        )
