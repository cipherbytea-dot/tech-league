"""Persistensi temuan hasil pemeriksaan deterministik ke tabel ``findings``.

Kontrak ``docs/KONTRAK_API.md`` §5.7. Keluaran alat dinormalkan menjadi baris
temuan dengan bukti halaman panduan dan lokasi pada draf. Tidak memuat isi
proposal ke log, dan pemanggilan ulang tidak membuat temuan ganda pada run yang
sama.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Confidence, Finding, FindingStatus, Severity

CITATION_UNMATCHED_CODE = "SITASI_TANPA_RUJUKAN"
CITATION_UNCITED_CODE = "RUJUKAN_TIDAK_DIKUTIP"
CITATION_UNMATCHED_TITLE = "Kutipan tanpa entri daftar pustaka"
CITATION_UNCITED_TITLE = "Rujukan tidak dikutip di badan proposal"
PENGGUGUR = Severity.PENGGUGUR
PASTI = Confidence.PASTI


def _excerpt(value: Any, limit: int = 300) -> str | None:
    """Potongan bukti yang aman disimpan; nilai kosong menjadi ``None``."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    return text[:limit]


def _locator(draft_page: int | None, paragraph_index: Any, section_index: Any) -> dict[str, int]:
    paragraph = int(paragraph_index) if isinstance(paragraph_index, int) else 0
    section = int(section_index) if isinstance(section_index, int) else 0
    return {"section": section, "paragraph": paragraph, "char": 0}


def number_finding_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Temuan keluaran ``check_numbers`` siap disimpan apa adanya."""
    return [dict(item) for item in data.get("findings") or [] if isinstance(item, dict)]


def compliance_finding_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Temuan keluaran ``check_compliance`` siap disimpan apa adanya.

    Keluaran alat sudah berbentuk temuan lengkap (kode, severity, bukti, dan
    proposal aksi revisi bila ada), sehingga dinormalkan tanpa pemetaan ulang.
    """
    return [dict(item) for item in data.get("findings") or [] if isinstance(item, dict)]


def citation_finding_items(
    data: dict[str, Any],
    *,
    guide_page: int | None = None,
) -> list[dict[str, Any]]:
    """Petakan hasil lintas-cek sitasi dua arah menjadi temuan siap disimpan."""
    items: list[dict[str, Any]] = []
    for citation in data.get("unmatched_citations") or []:
        if not isinstance(citation, dict):
            continue
        raw = str(citation.get("raw") or "").strip()
        if not raw:
            continue
        items.append(
            {
                "code": CITATION_UNMATCHED_CODE,
                "title": CITATION_UNMATCHED_TITLE,
                "description": f"Kutipan {raw} tidak memiliki pasangan di daftar pustaka.",
                "severity": PENGGUGUR.value,
                "confidence": PASTI.value,
                "evidence": {
                    "guide_page": guide_page,
                    "draft_page": citation.get("page"),
                    "draft_locator": _locator(
                        citation.get("page"),
                        citation.get("paragraph_index"),
                        0,
                    ),
                    "excerpt": _excerpt(raw),
                },
                "proposal": None,
            }
        )
    for reference in data.get("uncited_references") or []:
        if not isinstance(reference, dict):
            continue
        raw = str(reference.get("raw") or "").strip()
        if not raw:
            continue
        items.append(
            {
                "code": CITATION_UNCITED_CODE,
                "title": CITATION_UNCITED_TITLE,
                "description": f"Entri daftar pustaka {raw} tidak dikutip di badan proposal.",
                "severity": PENGGUGUR.value,
                "confidence": PASTI.value,
                "evidence": {
                    "guide_page": guide_page,
                    "draft_page": None,
                    "draft_locator": _locator(None, 0, 0),
                    "excerpt": _excerpt(raw),
                },
                "proposal": None,
            }
        )
    return items


def _key(item: dict[str, Any]) -> tuple[str, str | None]:
    evidence = item.get("evidence") if isinstance(item.get("evidence"), dict) else {}
    return (str(item.get("code") or ""), _excerpt(evidence.get("excerpt")))


async def _existing_keys(session: AsyncSession, run_id: uuid.UUID) -> set[tuple[str, str | None]]:
    rows = await session.scalars(sa.select(Finding).where(Finding.run_id == run_id))
    keys: set[tuple[str, str | None]] = set()
    for finding in rows:
        evidence = finding.evidence if isinstance(finding.evidence, dict) else {}
        keys.add((finding.code, _excerpt(evidence.get("excerpt"))))
    return keys


async def persist_findings(
    session: AsyncSession,
    run_id: uuid.UUID,
    items: list[dict[str, Any]],
) -> list[Finding]:
    """Simpan temuan unik per run; kembalikan baris yang baru dibuat."""
    if not items:
        return []
    existing = await _existing_keys(session, run_id)
    now = datetime.now(UTC)
    created: list[Finding] = []
    for item in items:
        key = _key(item)
        if key in existing:
            continue
        existing.add(key)
        severity = Severity(str(item.get("severity") or Severity.CATATAN.value))
        confidence = Confidence(str(item.get("confidence") or Confidence.PASTI.value))
        evidence = item.get("evidence") if isinstance(item.get("evidence"), dict) else {}
        proposal = item.get("proposal") if isinstance(item.get("proposal"), dict) else None
        finding = Finding(
            id=uuid.uuid4(),
            run_id=run_id,
            code=str(item.get("code") or "")[:64],
            title=str(item.get("title") or "")[:200],
            description=str(item.get("description") or ""),
            severity=severity,
            confidence=confidence,
            evidence=evidence,
            status=FindingStatus.OPEN,
            proposal=proposal,
            created_at=now,
            updated_at=now,
        )
        session.add(finding)
        created.append(finding)
    await session.flush()
    return created


def finding_payload(row: Finding) -> dict[str, Any]:
    """Bentuk objek ``Finding`` sesuai kontrak §5.7 untuk pemilik proyek.

    ``excerpt`` ikut disertakan; hanya tautan baca-saja yang menyembunyikannya.
    """
    evidence = row.evidence if isinstance(row.evidence, dict) else {}
    proposal = row.proposal if isinstance(row.proposal, dict) else None
    return {
        "id": str(row.id),
        "code": row.code,
        "title": row.title,
        "description": row.description,
        "severity": row.severity.value,
        "confidence": row.confidence.value,
        "evidence": {
            "guide_page": evidence.get("guide_page"),
            "draft_page": evidence.get("draft_page"),
            "draft_locator": evidence.get("draft_locator"),
            "excerpt": evidence.get("excerpt"),
        },
        "status": row.status.value,
        "proposal": proposal,
        "ai_note": row.ai_note,
    }


async def load_run_findings(
    session: AsyncSession,
    run_id: uuid.UUID,
    *,
    severity: Severity | None = None,
    status: FindingStatus | None = None,
    confidence: Confidence | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Finding], int]:
    """Temuan satu run, urut penggugur dulu lalu ``created_at``.

    Mengembalikan ``(baris, total)`` sebelum paginasi; filter opsional mengikuti
    kontrak §5.7.
    """
    filters: list[Any] = [Finding.run_id == run_id]
    if severity is not None:
        filters.append(Finding.severity == severity)
    if status is not None:
        filters.append(Finding.status == status)
    if confidence is not None:
        filters.append(Finding.confidence == confidence)
    total = int(
        await session.scalar(sa.select(sa.func.count()).select_from(Finding).where(*filters)) or 0
    )
    rows = list(
        await session.scalars(
            sa.select(Finding)
            .where(*filters)
            .order_by(
                sa.case((Finding.severity == Severity.PENGGUGUR, 0), else_=1),
                Finding.created_at,
                Finding.id,
            )
            .offset(offset)
            .limit(limit)
        )
    )
    return rows, total
