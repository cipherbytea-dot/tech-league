"""Uji login, token, dan meta alat."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
import sqlalchemy as sa
from httpx import AsyncClient

from app.api.deps import get_now
from app.config import load_settings
from app.db.models import PasswordResetToken
from app.middleware.auth_refresh import REFRESHED_TOKEN_HEADER
from app.services.rate_limit import SlidingWindowLimiter
from app.services.security import (
    decode_access_token,
    generate_password_reset_token,
    hash_password,
    hash_password_reset_token,
    verify_password,
)


def _capture_reset_emails(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    sent: list[dict[str, str]] = []

    async def fake_send(_settings: Any, *, to: str, token: str) -> dict[str, Any]:
        sent.append({"to": to, "token": token})
        return {"provider": "test", "to": to, "sent_at": "test-mode"}

    monkeypatch.setattr("app.api.routes.auth.send_password_reset_email", fake_send)
    return sent


@pytest.mark.asyncio
async def test_login_password_benar_mengembalikan_token(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "pengusul@telisik.example", "password": "rahasia123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600
    assert body["user"]["role"] == "pengusul"
    assert body["user"]["email"] == "pengusul@telisik.example"
    assert "password_hash" not in body["user"]

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["user"]["full_name"] == "Rani Pengusul"


@pytest.mark.asyncio
async def test_login_password_salah_menolak(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "pengusul@telisik.example", "password": "salah-sekali"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


@pytest.mark.asyncio
async def test_token_tanpa_bearer_menolak(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"
    assert REFRESHED_TOKEN_HEADER not in response.headers


@pytest.mark.asyncio
async def test_token_kedaluwarsa_menolak(app: Any, client: AsyncClient) -> None:
    user = app.state.dataset.owner
    expired = jwt.encode(
        {
            "sub": str(user.id),
            "role": "pengusul",
            "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
            "jti": "uji-kedaluwarsa",
        },
        app.state.settings.jwt_secret,
        algorithm="HS256",
    )

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"
    assert REFRESHED_TOKEN_HEADER not in response.headers


@pytest.mark.asyncio
async def test_request_terautentikasi_mengembalikan_token_segar(
    app: Any,
    client: AsyncClient,
) -> None:
    user = app.state.dataset.owner
    settings = app.state.settings
    now = datetime.now(UTC)
    short_lived = jwt.encode(
        {
            "sub": str(user.id),
            "role": "pengusul",
            "iat": int((now - timedelta(minutes=50)).timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "jti": "uji-geser",
        },
        settings.jwt_secret,
        algorithm="HS256",
    )

    response = await client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {short_lived}",
            "Origin": "http://localhost:3000",
        },
    )

    assert response.status_code == 200
    refreshed = response.headers.get(REFRESHED_TOKEN_HEADER)
    assert refreshed is not None
    assert refreshed != short_lived
    assert REFRESHED_TOKEN_HEADER in response.headers["access-control-expose-headers"]
    claims = decode_access_token(refreshed, settings)
    assert claims["sub"] == str(user.id)
    assert claims["role"] == "pengusul"
    assert claims["jti"] != "uji-geser"
    assert claims["exp"] >= int(now.timestamp()) + 60 * 60 - 1

    follow_up = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {refreshed}"},
    )
    assert follow_up.status_code == 200


def test_default_jwt_expires_60_menit() -> None:
    settings = load_settings({"APP_ENV": "development"})

    assert settings.jwt_expires_minutes == 60


def test_hash_kata_sandi_tidak_mengembalikan_asli() -> None:
    stored = hash_password("rahasia123")

    assert stored.startswith("scrypt$")
    assert "rahasia123" not in stored
    assert verify_password("rahasia123", stored)
    assert not verify_password("salah", stored)
    assert not verify_password("rahasia123", "bukan-hash")


@pytest.mark.asyncio
async def test_meta_tools_tanpa_autentikasi_dua_belas_alat(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/v1/meta/tools")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "public, max-age=3600"
    items = response.json()["items"]
    assert len(items) == 12
    assert items[0]["name"] == "read_document"
    assert items[-1]["name"] == "send_package"


@pytest.mark.asyncio
async def test_register_membuat_akun_pengusul_dan_token(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "Baru@Kampus.ac.id",
            "password": "sandiBaru8",
            "full_name": "Rina Baru",
            "institution": "Universitas Baru",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600
    assert body["user"]["email"] == "baru@kampus.ac.id"
    assert body["user"]["role"] == "pengusul"
    assert body["user"]["full_name"] == "Rina Baru"
    assert body["user"]["institution"] == "Universitas Baru"
    assert "password_hash" not in body["user"]

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "baru@kampus.ac.id"

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "baru@kampus.ac.id", "password": "sandiBaru8"},
    )
    assert login.status_code == 200


@pytest.mark.asyncio
async def test_register_surel_terdaftar_409(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "Pengusul@telisik.example",
            "password": "sandiBaru8",
            "full_name": "Duplikat",
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_TAKEN"


@pytest.mark.asyncio
async def test_register_kata_sandi_pendek_400(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "pendek@kampus.ac.id",
            "password": "tujuh77",
            "full_name": "Sandi Pendek",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_register_surel_tidak_valid_400(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "bukan-surel",
            "password": "sandiBaru8",
            "full_name": "Surel Salah",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_request_reset_selalu_202_dan_tidak_enumerasi(
    app: Any,
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent = _capture_reset_emails(monkeypatch)

    known = await client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "pengusul@telisik.example"},
    )
    unknown = await client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "tidak-ada@telisik.example"},
    )

    assert known.status_code == 202
    assert unknown.status_code == 202
    assert known.json() == {"status": "accepted"}
    assert unknown.json() == {"status": "accepted"}
    assert len(sent) == 1
    assert sent[0]["to"] == "pengusul@telisik.example"
    assert sent[0]["token"] not in known.text

    async with app.state.session_factory() as session:
        rows = list(await session.scalars(sa.select(PasswordResetToken)))
    assert len(rows) == 1
    assert rows[0].token_hash == hash_password_reset_token(sent[0]["token"])
    assert rows[0].token_hash != sent[0]["token"]


@pytest.mark.asyncio
async def test_request_reset_gagal_surel_tetap_202(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail_send(_settings: Any, **_kwargs: Any) -> dict[str, Any]:
        raise RuntimeError("SMTP mati")

    monkeypatch.setattr("app.api.routes.auth.send_password_reset_email", fail_send)

    response = await client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "pengusul@telisik.example"},
    )

    assert response.status_code == 202
    assert response.json() == {"status": "accepted"}


@pytest.mark.asyncio
async def test_confirm_reset_mengganti_sandi_dan_sekali_pakai(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent = _capture_reset_emails(monkeypatch)
    await client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "pengusul@telisik.example"},
    )
    token = sent[0]["token"]

    response = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "sandiBaru8"},
    )

    assert response.status_code == 204
    assert response.content == b""

    old = await client.post(
        "/api/v1/auth/login",
        json={"email": "pengusul@telisik.example", "password": "rahasia123"},
    )
    assert old.status_code == 401

    new = await client.post(
        "/api/v1/auth/login",
        json={"email": "pengusul@telisik.example", "password": "sandiBaru8"},
    )
    assert new.status_code == 200

    replay = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "sandiLain8"},
    )
    assert replay.status_code == 400
    assert replay.json()["error"]["code"] == "INVALID_RESET_TOKEN"


@pytest.mark.asyncio
async def test_confirm_reset_token_kedaluwarsa_15_menit(
    app: Any,
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frozen = datetime(2026, 12, 18, 8, 30, tzinfo=UTC)
    app.dependency_overrides[get_now] = lambda: frozen
    try:
        sent = _capture_reset_emails(monkeypatch)
        await client.post(
            "/api/v1/auth/password-reset/request",
            json={"email": "pengusul@telisik.example"},
        )
        token = sent[0]["token"]

        async with app.state.session_factory() as session:
            row = await session.scalar(sa.select(PasswordResetToken))
        assert row is not None
        expires = row.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        assert expires == frozen + timedelta(minutes=15)

        app.dependency_overrides[get_now] = lambda: frozen + timedelta(minutes=15)
        expired = await client.post(
            "/api/v1/auth/password-reset/confirm",
            json={"token": token, "new_password": "sandiBaru8"},
        )

        assert expired.status_code == 400
        assert expired.json()["error"]["code"] == "INVALID_RESET_TOKEN"
    finally:
        app.dependency_overrides.pop(get_now, None)


@pytest.mark.asyncio
async def test_confirm_reset_token_tidak_valid_400(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": "token-tidak-ada", "new_password": "sandiBaru8"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_RESET_TOKEN"


@pytest.mark.asyncio
async def test_confirm_reset_kata_sandi_pendek_400(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": "apa-saja", "new_password": "pendek"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_login_rate_limit_429(app: Any, client: AsyncClient) -> None:
    app.state.login_limiter = SlidingWindowLimiter(2, 60.0)
    payload = {"email": "pengusul@telisik.example", "password": "salah-sekali"}

    for _ in range(2):
        rejected = await client.post("/api/v1/auth/login", json=payload)
        assert rejected.status_code == 401

    limited = await client.post("/api/v1/auth/login", json=payload)

    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"


def test_hash_token_reset_sha256_dan_acak() -> None:
    first = generate_password_reset_token()
    second = generate_password_reset_token()

    assert first != second
    assert len(first) >= 32
    digest = hash_password_reset_token(first)
    assert len(digest) == 64
    assert digest == hashlib.sha256(first.encode()).hexdigest()
    assert digest != first
