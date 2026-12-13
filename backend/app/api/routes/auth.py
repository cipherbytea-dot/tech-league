"""Autentikasi Bearer JWT: login dan profil akun."""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, SessionDep, SettingsDep
from app.api.errors import ApiError
from app.db.models import User
from app.services.security import create_access_token, verify_password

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


@router.post("/login")
async def login(
    body: LoginRequest,
    session: SessionDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    """Tukar surel dan kata sandi dengan token akses."""
    email = body.email.strip().lower()
    user = await session.scalar(sa.select(User).where(User.email == email))
    if user is None or not verify_password(body.password, user.password_hash):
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
