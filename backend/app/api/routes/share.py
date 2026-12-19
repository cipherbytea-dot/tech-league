"""Endpoint tautan baca-saja tanpa login (kontrak §5.12 dan §10)."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Header, Path, Query, Response
from pydantic import BaseModel, Field

from app.api.deps import (
    CurrentUser,
    NowDep,
    SessionDep,
    SettingsDep,
    ShareLimiterDep,
    ensure_project_access,
)
from app.api.errors import ApiError
from app.db.models import Project, ShareLink
from app.services.idempotency import (
    normalize_key,
    recall,
    remember,
    request_fingerprint,
)
from app.services.share_links import (
    DEFAULT_EXPIRY_DAYS,
    MAX_EXPIRY_DAYS,
    MIN_EXPIRY_DAYS,
    build_share_payload,
    create_share_link,
    hash_share_token,
    list_share_links,
    resolve_share_link,
    revoke_share_link,
    share_link_payload,
    share_url,
)

router = APIRouter(tags=["share"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_TOKEN_LENGTH = 256


class CreateShareLinkRequest(BaseModel):
    """Isi ``POST /projects/{project_id}/share-links``."""

    expires_in_days: int = Field(
        default=DEFAULT_EXPIRY_DAYS,
        ge=MIN_EXPIRY_DAYS,
        le=MAX_EXPIRY_DAYS,
    )


async def _load_project(session: SessionDep, project_id: uuid.UUID) -> Project:
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    return project


def _require_owner(project: Project, user: CurrentUser) -> None:
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang boleh mengelola tautan.")


@router.post("/projects/{project_id}/share-links", status_code=201)
async def create_project_share_link(
    project_id: uuid.UUID,
    body: CreateShareLinkRequest,
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
    settings: SettingsDep,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
) -> dict[str, Any]:
    """Buat tautan baca-saja; token asli hanya muncul pada respons ini."""
    key = normalize_key(idempotency_key)
    scope = f"share:{project_id}"
    payload = body.model_dump(mode="json")
    fingerprint = request_fingerprint(scope, payload)

    project = await _load_project(session, project_id)
    ensure_project_access(project, user)
    _require_owner(project, user)
    replay = await recall(session, key, scope, fingerprint)
    if replay is not None:
        return replay["body"]

    link, raw_token = await create_share_link(
        session,
        project,
        user,
        days=body.expires_in_days,
        now=now,
        public_app_url=settings.public_app_url,
    )
    await session.commit()
    response_body = {
        "id": str(link.id),
        "token": raw_token,
        "url": share_url(settings.public_app_url, raw_token),
        "expires_at": share_link_payload(link)["expires_at"],
    }
    remember(session, key, scope, fingerprint, 201, response_body)
    await session.commit()
    return response_body


@router.get("/projects/{project_id}/share-links")
async def list_project_share_links(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar tautan proyek tanpa token asli."""
    project = await _load_project(session, project_id)
    ensure_project_access(project, user)
    rows, total = await list_share_links(session, project.id, limit=limit, offset=offset)
    return {
        "items": [share_link_payload(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.delete("/share-links/{share_link_id}", status_code=204)
async def revoke_project_share_link(
    share_link_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
) -> Response:
    """Cabut tautan; hanya pemilik proyek terkait."""
    link = await session.get(ShareLink, share_link_id)
    if link is None:
        raise ApiError(404, "NOT_FOUND", "Tautan tidak ditemukan.")
    project = await session.get(Project, link.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Tautan tidak ditemukan.")
    ensure_project_access(project, user)
    await revoke_share_link(session, link, project, user, now=now)
    await session.commit()
    return Response(status_code=204)


@router.get("/share/{token}")
async def read_shared_project(
    token: Annotated[str, Path(min_length=1, max_length=MAX_TOKEN_LENGTH)],
    response: Response,
    session: SessionDep,
    now: NowDep,
    share_limiter: ShareLimiterDep,
) -> dict[str, Any]:
    """Baca ringkasan proyek lewat tautan tanpa login; hanya baca-saja."""
    rate_key = f"share:{hash_share_token(token)}"
    if not share_limiter.allow(rate_key):
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Terlalu banyak permintaan untuk tautan ini.",
            headers={"Retry-After": str(share_limiter.retry_after(rate_key))},
        )

    _link, project = await resolve_share_link(session, token, now=now)
    payload = await build_share_payload(session, project)
    response.headers["X-Robots-Tag"] = "noindex"
    return payload
