"""Autentikasi Bearer JWT: login dan profil akun."""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, LoginLimiterDep, SessionDep, SettingsDep
from app.api.errors import ApiError
from app.db.models import User
from app.services.rate_limit import client_key
from app.services.security import burn_password_check, create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)


def user_payload(user: User) -> dict[str, Any]:
    """Objek pengguna publik tanpa hash kata sandi."""
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "institution": user.institution,
    }


def _rate_limit_keys(request: Request, email: str) -> tuple[str, str]:
    ip = request.client.host if request.client else "tanpa-ip"
    return client_key("ip", ip), client_key("email", email)


def _enforce_rate_limit(
    limiter: LoginLimiterDep,
    keys: tuple[str, str],
) -> None:
    """Tolak percobaan berlebih sebelum menyentuh basis data atau scrypt."""
    for key in keys:
        if limiter.allow(key):
            continue
        retry_after = max(1, limiter.retry_after(key))
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Terlalu banyak percobaan masuk. Coba lagi sebentar.",
            details={"retry_after_seconds": retry_after},
            headers={"Retry-After": str(retry_after)},
        )


@router.post("/login")
async def login(
    body: LoginRequest,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    limiter: LoginLimiterDep,
) -> dict[str, Any]:
    """Tukar surel dan kata sandi dengan token akses, dengan batas laju."""
    email = body.email.strip().lower()
    _enforce_rate_limit(limiter, _rate_limit_keys(request, email))

    user = await session.scalar(sa.select(User).where(User.email == email))
    if user is None:
        # Waktu balasan disamakan supaya keberadaan akun tidak bocor.
        burn_password_check(body.password)
        raise ApiError(401, "INVALID_CREDENTIALS", "Surel atau kata sandi salah.")
    if not verify_password(body.password, user.password_hash):
        raise ApiError(401, "INVALID_CREDENTIALS", "Surel atau kata sandi salah.")

    token, expires_in = create_access_token(user, settings)
    return {
        "user": user_payload(user),
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
    }


@router.get("/me")
async def me(user: CurrentUser) -> dict[str, Any]:
    """Profil pemilik token."""
    return {"user": user_payload(user)}
