"""Perpanjangan sesi geser: token baru pada setiap request terautentikasi."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

import jwt
from fastapi import Request, Response

from app.config import Settings
from app.services.security import decode_access_token, refresh_access_token

REFRESHED_TOKEN_HEADER = "X-Refreshed-Token"


def _bearer_token(request: Request) -> str | None:
    scheme, _, raw = request.headers.get("authorization", "").partition(" ")
    token = raw.strip()
    if scheme.lower() != "bearer" or not token:
        return None
    return token


async def auth_refresh_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Terbitkan token baru bila Bearer valid dan sertakan di header respons."""
    response = await call_next(request)
    token = _bearer_token(request)
    if token is None or response.status_code == 401:
        return response

    settings: Settings = request.app.state.settings
    try:
        claims = decode_access_token(token, settings)
    except jwt.PyJWTError:
        return response

    refreshed, _expires_in = refresh_access_token(claims, settings)
    response.headers[REFRESHED_TOKEN_HEADER] = refreshed
    return response
