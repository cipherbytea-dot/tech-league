"""Tautan baca-saja tanpa login untuk satu proyek (kontrak §5.12 dan §10).

Token asli hanya dikembalikan sekali; basis data menyimpan hash SHA-256.
Tautan hanya membaca ringkasan, tanpa berkas, tanpa surel, dan tanpa kutipan
mentah. Masa berlaku dipilih peneliti 1–30 hari (default 7) dan tidak pernah
melewati jendela retensi proyek.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import ApiError
from app.db.models import Finding, Project, Reference, ShareLink, User
from app.services.audit import record_audit
from app.services.package import DISCLAIMER
from app.services.run_view import deadline_label, latest_run, to_iso_z

MIN_EXPIRY_DAYS = 1
MAX_EXPIRY_DAYS = 30
DEFAULT_EXPIRY_DAYS = 7
TOKEN_BYTES = 32


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def hash_share_token(token: str) -> str:
    """Hash token tautan; hanya nilai ini yang disimpan."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_share_token() -> str:
    """Token acak URL-safe 32 byte."""
    return secrets.token_urlsafe(TOKEN_BYTES)


def resolve_expiry(now: datetime, days: int, retention_expires_at: datetime | None) -> datetime:
    """Hitung masa berlaku tautan, dibatasi jendela retensi proyek."""
    if days < MIN_EXPIRY_DAYS or days > MAX_EXPIRY_DAYS:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            f"Masa berlaku tautan wajib {MIN_EXPIRY_DAYS} sampai {MAX_EXPIRY_DAYS} hari.",
            details={"field": "expires_in_days"},
        )
    requested = _as_utc(now) + timedelta(days=days)
    if retention_expires_at is None:
        return requested
    retention = _as_utc(retention_expires_at)
    if retention <= _as_utc(now):
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Masa simpan proyek sudah berakhir; tautan tidak dapat dibuat.",
        )
    return min(requested, retention)


async def create_share_link(
    session: AsyncSession,
    project: Project,
    user: User,
    *,
    days: int,
    now: datetime,
    public_app_url: str,
) -> tuple[ShareLink, str]:
    """Buat tautan baru dan kembalikan token asli sekali saja."""
    expires_at = resolve_expiry(now, days, project.retention_expires_at)
    raw_token = generate_share_token()
    link = ShareLink(
        id=uuid.uuid4(),
        project_id=project.id,
        token_hash=hash_share_token(raw_token),
        expires_at=expires_at,
        created_by=user.id,
        created_at=now,
    )
    session.add(link)
    await session.flush()
    record_audit(
        session,
        project_id=project.id,
        action="share.created",
        target_type="share",
        target_id=link.id,
        actor_id=user.id,
        metadata={"share_id": str(link.id)},
        now=now,
    )
    return link, raw_token


def share_url(public_app_url: str, token: str) -> str:
    """URL publik yang ditampilkan ke peneliti."""
    return f"{public_app_url.rstrip('/')}/share/{token}"


def share_link_payload(link: ShareLink) -> dict[str, Any]:
    """Objek daftar tanpa token asli."""
    return {
        "id": str(link.id),
        "expires_at": to_iso_z(link.expires_at),
        "revoked_at": to_iso_z(link.revoked_at),
        "created_at": to_iso_z(link.created_at),
    }


async def list_share_links(
    session: AsyncSession,
    project_id: uuid.UUID,
    *,
    limit: int,
    offset: int,
) -> tuple[list[ShareLink], int]:
    """Daftar tautan proyek, terbaru lebih dulu."""
    total = await session.scalar(
        sa.select(sa.func.count()).select_from(ShareLink).where(ShareLink.project_id == project_id)
    )
    rows = list(
        await session.scalars(
            sa.select(ShareLink)
            .where(ShareLink.project_id == project_id)
            .order_by(ShareLink.created_at.desc(), ShareLink.id.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    return rows, int(total or 0)


async def revoke_share_link(
    session: AsyncSession,
    link: ShareLink,
    project: Project,
    user: User,
    *,
    now: datetime,
) -> None:
    """Cabut tautan; pencabutan ulang tetap idempoten."""
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang boleh mencabut tautan.")
    if link.revoked_at is not None:
        return
    link.revoked_at = now
    record_audit(
        session,
        project_id=project.id,
        action="share.revoked",
        target_type="share",
        target_id=link.id,
        actor_id=user.id,
        metadata={"share_id": str(link.id)},
        now=now,
    )


async def resolve_share_link(
    session: AsyncSession,
    token: str,
    *,
    now: datetime,
) -> tuple[ShareLink, Project]:
    """Muat tautan publik; bedakan tidak ada/kedaluwarsa (404) dan dicabut (410)."""
    link = await session.scalar(
        sa.select(ShareLink).where(ShareLink.token_hash == hash_share_token(token))
    )
    if link is None:
        raise ApiError(404, "NOT_FOUND", "Tautan tidak ditemukan atau sudah kedaluwarsa.")
    if link.revoked_at is not None:
        raise ApiError(410, "GONE", "Tautan sudah dicabut oleh pemilik proyek.")
    if _as_utc(link.expires_at) <= _as_utc(now):
        raise ApiError(404, "NOT_FOUND", "Tautan tidak ditemukan atau sudah kedaluwarsa.")

    project = await session.get(Project, link.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Tautan tidak ditemukan atau sudah kedaluwarsa.")
    if project.retention_expires_at is not None and _as_utc(
        project.retention_expires_at
    ) <= _as_utc(now):
        raise ApiError(404, "NOT_FOUND", "Tautan tidak ditemukan atau sudah kedaluwarsa.")
    return link, project


async def build_share_payload(
    session: AsyncSession,
    project: Project,
) -> dict[str, Any]:
    """Ringkasan baca-saja: tanpa kutipan, berkas, surel, atau jejak audit."""
    run = await latest_run(session, project.id)
    findings: list[dict[str, Any]] = []
    if run is not None:
        rows = list(
            await session.scalars(
                sa.select(Finding)
                .where(Finding.run_id == run.id)
                .order_by(Finding.created_at, Finding.id)
            )
        )
        for row in rows:
            evidence = row.evidence if isinstance(row.evidence, dict) else {}
            findings.append(
                {
                    "code": row.code,
                    "title": row.title,
                    "severity": row.severity.value,
                    "confidence": row.confidence.value,
                    "evidence": {
                        "guide_page": evidence.get("guide_page"),
                        "draft_page": evidence.get("draft_page"),
                    },
                    "status": row.status.value,
                }
            )

    references = [
        {
            "title": row.title,
            "authors": row.authors,
            "year": row.year,
            "status": row.status.value,
            "verified_via": row.verified_via.value if row.verified_via else None,
        }
        for row in await session.scalars(
            sa.select(Reference)
            .where(Reference.project_id == project.id)
            .order_by(Reference.created_at, Reference.id)
        )
    ]

    return {
        "project": {
            "title": project.title,
            "scheme_name": project.scheme_name,
            "deadline_label": deadline_label(project.deadline_at),
        },
        "readiness": {
            "penggugur_open": run.penggugur_open if run else 0,
            "catatan_open": run.catatan_open if run else 0,
            "readiness_score": run.readiness_score if run else None,
        },
        "findings": findings,
        "references": references,
        "disclaimer": DISCLAIMER,
    }
