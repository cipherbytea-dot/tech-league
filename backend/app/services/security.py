"""Kata sandi dan token akses.

Hash kata sandi memakai ``hashlib.scrypt`` dari pustaka standar supaya tidak
menambah dependensi berlisensi khusus. Token memakai JWT HS256 sesuai kontrak.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.config import Settings
from app.db.models import User

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
ALGORITHM = "HS256"
RESET_TOKEN_BYTES = 32
RESET_TOKEN_TTL_MINUTES = 15


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _unb64(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def hash_password(password: str) -> str:
    """Hash kata sandi dengan garam acak dan parameter scrypt tetap."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    """Bandingkan kata sandi dengan hash tersimpan secara waktu tetap."""
    try:
        scheme, n, r, p, salt_text, digest_text = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=_unb64(salt_text),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(_unb64(digest_text)),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest, _unb64(digest_text))


def _encode_access_token(
    subject: str,
    role: str,
    settings: Settings,
    issued_at: datetime,
) -> tuple[str, int]:
    expires_in = settings.jwt_expires_minutes * 60
    claims: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "iat": int(issued_at.timestamp()),
        "exp": int((issued_at + timedelta(seconds=expires_in)).timestamp()),
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(claims, settings.jwt_secret, algorithm=ALGORITHM)
    return token, expires_in


def create_access_token(
    user: User,
    settings: Settings,
    *,
    now: datetime | None = None,
) -> tuple[str, int]:
    """Buat token Bearer dan kembalikan umur token dalam detik."""
    issued_at = now or datetime.now(UTC)
    return _encode_access_token(str(user.id), user.role.value, settings, issued_at)


def refresh_access_token(
    claims: dict[str, Any],
    settings: Settings,
    *,
    now: datetime | None = None,
) -> tuple[str, int]:
    """Terbitkan token baru dengan masa berlaku geser dari klaim yang sudah sah."""
    issued_at = now or datetime.now(UTC)
    return _encode_access_token(claims["sub"], claims["role"], settings, issued_at)


def decode_access_token(
    token: str,
    settings: Settings,
) -> dict[str, Any]:
    """Dekode dan verifikasi token; galat JWT diteruskan ke pemanggil."""
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[ALGORITHM],
        options={"require": ["sub", "role", "exp", "jti"]},
    )


# Hash umpan dibangkitkan sekali saat modul dimuat, bukan per permintaan.
# Dipakai ``burn_password_check`` agar surel tak terdaftar memakan waktu sama.
DUMMY_HASH = hash_password("kata-sandi-umpan-telisik")


def burn_password_check(password: str) -> None:
    """Jalankan satu verifikasi umpan; hasilnya selalu diabaikan."""
    verify_password(password, DUMMY_HASH)


def generate_password_reset_token() -> str:
    """Token pemulihan acak 32 byte (base64url) untuk tautan surel."""
    return secrets.token_urlsafe(RESET_TOKEN_BYTES)


def hash_password_reset_token(token: str) -> str:
    """SHA-256 hex token pemulihan; hanya hash ini yang disimpan."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
