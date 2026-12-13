"""Uji login, token, dan meta alat."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from httpx import AsyncClient

from app.services.security import hash_password, verify_password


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
