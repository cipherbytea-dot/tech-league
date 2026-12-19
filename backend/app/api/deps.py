"""Dependency FastAPI: sesi, broker, pengguna, dan pemeriksaan akses."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import ApiError
from app.config import Settings
from app.db.models import Project, Run, User
from app.services.rate_limit import SlidingWindowLimiter
from app.services.run_events import RunEventBroker
from app.services.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_settings(request: Request) -> Settings:
    """Ambil konfigurasi yang dipasang pada ``app.state``."""
    return request.app.state.settings


def get_broker(request: Request) -> RunEventBroker:
    """Ambil broker event dalam proses untuk aplikasi ini."""
    return request.app.state.broker


def get_login_limiter(request: Request) -> SlidingWindowLimiter:
    """Ambil pembatas laju login milik aplikasi ini."""
    return request.app.state.login_limiter


def get_share_limiter(request: Request) -> SlidingWindowLimiter:
    """Ambil pembatas laju tautan baca-saja milik aplikasi ini."""
    return request.app.state.share_limiter


def get_now() -> datetime:
    """Waktu sekarang UTC; dapat ditimpa uji agar hitung mundur deterministik."""
    return datetime.now(UTC)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Satu sesi per permintaan; selalu ditutup setelah respons."""
    async with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
BrokerDep = Annotated[RunEventBroker, Depends(get_broker)]
LoginLimiterDep = Annotated[SlidingWindowLimiter, Depends(get_login_limiter)]
ShareLimiterDep = Annotated[SlidingWindowLimiter, Depends(get_share_limiter)]
NowDep = Annotated[datetime, Depends(get_now)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
    settings: SettingsDep,
) -> User:
    """Verifikasi Bearer JWT dan muat pengguna dari basis data."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApiError(401, "UNAUTHENTICATED", "Token akses tidak dikirim.")

    try:
        claims = decode_access_token(credentials.credentials, settings)
    except jwt.ExpiredSignatureError as error:
        raise ApiError(401, "UNAUTHENTICATED", "Token akses kedaluwarsa.") from error
    except jwt.PyJWTError as error:
        raise ApiError(401, "UNAUTHENTICATED", "Token akses tidak valid.") from error

    try:
        user_id = uuid.UUID(claims["sub"])
    except (KeyError, ValueError) as error:
        raise ApiError(401, "UNAUTHENTICATED", "Token akses tidak valid.") from error

    user = await session.get(User, user_id)
    if user is None:
        raise ApiError(401, "UNAUTHENTICATED", "Akun token tidak ditemukan.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def ensure_project_access(project: Project, user: User) -> None:
    """Hanya peneliti pemilik proyek yang boleh membukanya."""
    if project.owner_id == user.id:
        return
    raise ApiError(403, "FORBIDDEN", "Anda tidak berhak membuka proyek ini.")


def ensure_run_access(
    run: Run,
    project: Project,
    user: User,
) -> None:
    """Akses run mengikuti akses proyek induknya."""
    if run.project_id != project.id:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    ensure_project_access(project, user)
