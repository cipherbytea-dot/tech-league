"""Autentikasi Bearer JWT: login, registrasi, profil, dan pemulihan sandi."""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, LoginLimiterDep, NowDep, SessionDep, SettingsDep
from app.api.errors import ApiError
from app.config import Settings
from app.db.models import PasswordResetToken, Role, User
from app.services.email import send_password_reset_email
from app.services.rate_limit import client_key
from app.services.security import (
    RESET_TOKEN_TTL_MINUTES,
    burn_password_check,
    create_access_token,
    generate_password_reset_token,
    hash_password,
    hash_password_reset_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger("telisik.auth")

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
INVALID_RESET_MESSAGE = "Tautan pemulihan tidak valid atau sudah kedaluwarsa. Minta tautan baru."


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=200)
    full_name: str = Field(min_length=1, max_length=120)
    institution: str | None = Field(default=None, max_length=160)


class PasswordResetRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)


class PasswordResetConfirmRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)
    new_password: str = Field(min_length=8, max_length=200)


def user_payload(user: User) -> dict[str, Any]:
    """Objek pengguna publik tanpa hash kata sandi."""
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "institution": user.institution,
    }


def _normalize_email(raw: str) -> str:
    return raw.strip().lower()


def _validate_email(email: str) -> None:
    if not EMAIL_PATTERN.fullmatch(email):
        raise ApiError(400, "VALIDATION_ERROR", "Format surel tidak valid.")


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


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


def _auth_payload(user: User, settings: Settings) -> dict[str, Any]:
    token, expires_in = create_access_token(user, settings)
    return {
        "user": user_payload(user),
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
    }


@router.post("/register", status_code=201)
async def register(
    body: RegisterRequest,
    session: SessionDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    """Daftar akun peneliti baru dan langsung beri token akses."""
    email = _normalize_email(body.email)
    _validate_email(email)
    full_name = body.full_name.strip()
    if not full_name:
        raise ApiError(400, "VALIDATION_ERROR", "Medan full_name wajib diisi.")
    institution = (body.institution or "").strip() or None

    existing = await session.scalar(sa.select(User).where(User.email == email))
    if existing is not None:
        raise ApiError(409, "EMAIL_TAKEN", "Surel sudah terdaftar. Silakan masuk.")

    existing_name = await session.scalar(sa.select(User).where(User.full_name == full_name))
    if existing_name is not None:
        raise ApiError(
            409,
            "NAME_TAKEN",
            "Nama pengguna sudah digunakan. Silakan gunakan nama lain.",
        )

    user = User(
        email=email,
        password_hash=hash_password(body.password),
        full_name=full_name,
        role=Role.PENELITI,
        institution=institution,
    )
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise ApiError(409, "EMAIL_TAKEN", "Surel sudah terdaftar. Silakan masuk.") from error

    return _auth_payload(user, settings)


@router.delete("/me", status_code=204)
async def delete_me(
    user: CurrentUser,
    session: SessionDep,
) -> None:
    """Hapus akun pengguna yang sedang login dari basis data."""
    await session.delete(user)
    await session.commit()


@router.post("/login")
async def login(
    body: LoginRequest,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    limiter: LoginLimiterDep,
) -> dict[str, Any]:
    """Tukar surel dan kata sandi dengan token akses, dengan batas laju."""
    email = _normalize_email(body.email)
    _enforce_rate_limit(limiter, _rate_limit_keys(request, email))

    user = await session.scalar(sa.select(User).where(User.email == email))
    if user is None:
        # Waktu balasan disamakan supaya keberadaan akun tidak bocor.
        burn_password_check(body.password)
        raise ApiError(401, "INVALID_CREDENTIALS", "Surel atau kata sandi salah.")
    if not verify_password(body.password, user.password_hash):
        raise ApiError(401, "INVALID_CREDENTIALS", "Surel atau kata sandi salah.")

    return _auth_payload(user, settings)


@router.get("/me")
async def me(user: CurrentUser) -> dict[str, Any]:
    """Profil pemilik token."""
    return {"user": user_payload(user)}


@router.post("/password-reset/request", status_code=202)
async def request_password_reset(
    body: PasswordResetRequest,
    session: SessionDep,
    settings: SettingsDep,
    now: NowDep,
) -> dict[str, str]:
    """Selalu 202 agar keberadaan akun tidak dapat ditebak."""
    email = _normalize_email(body.email)
    user = await session.scalar(sa.select(User).where(User.email == email))
    if user is not None:
        raw_token = generate_password_reset_token()
        session.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_password_reset_token(raw_token),
                expires_at=now + timedelta(minutes=RESET_TOKEN_TTL_MINUTES),
                created_at=now,
            )
        )
        await session.commit()
        try:
            await send_password_reset_email(settings, to=user.email, token=raw_token)
        except Exception as error:  # noqa: BLE001 - respons 202 tidak boleh bocor
            logger.warning(
                "Gagal mengirim surel pemulihan kata sandi (%s).",
                type(error).__name__,
            )
    return {"status": "accepted"}


@router.post("/password-reset/confirm", status_code=204)
async def confirm_password_reset(
    body: PasswordResetConfirmRequest,
    session: SessionDep,
    now: NowDep,
) -> Response:
    """Ganti kata sandi dengan token sekali pakai yang belum kedaluwarsa."""
    token_hash = hash_password_reset_token(body.token)
    record = await session.scalar(
        sa.select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    if record is None or record.used_at is not None or _as_utc(record.expires_at) <= _as_utc(now):
        raise ApiError(400, "INVALID_RESET_TOKEN", INVALID_RESET_MESSAGE)

    user = await session.get(User, record.user_id)
    if user is None:
        raise ApiError(400, "INVALID_RESET_TOKEN", INVALID_RESET_MESSAGE)

    consumed = await session.execute(
        sa.update(PasswordResetToken)
        .where(
            PasswordResetToken.id == record.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    if consumed.rowcount != 1:
        await session.rollback()
        raise ApiError(400, "INVALID_RESET_TOKEN", INVALID_RESET_MESSAGE)

    user.password_hash = hash_password(body.new_password)
    user.updated_at = now
    # Token lain milik akun yang sama ikut tidak berlaku setelah sandi diganti.
    await session.execute(
        sa.update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    await session.commit()
    return Response(status_code=204)
