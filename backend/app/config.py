"""Konfigurasi aplikasi dari variabel lingkungan.

Nilai rahasia hanya dibaca dari lingkungan atau ``backend/.env`` yang tidak
ikut di-commit. Berkas ini tidak pernah menulis rahasia ke log.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
SQLITE_URL_PREFIX = "sqlite+aiosqlite:///"
DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///./.local/telisik.db"
DEFAULT_JWT_EXPIRES_MINUTES = 60
DEFAULT_HEARTBEAT_SECONDS = 15.0
DEFAULT_EVENT_POLL_SECONDS = 1.5
DEFAULT_EVENT_BATCH_LIMIT = 200
DEFAULT_LOGIN_RATE_LIMIT = 10
DEFAULT_SHARE_RATE_LIMIT = 60
DEFAULT_PUBLIC_APP_URL = "http://localhost:3000"
DEFAULT_PAYLOAD_MAX_BYTES = 4096
DEFAULT_EVENT_MESSAGE_MAX = 300
DEFAULT_MONITORING_INTERVAL_HOURS = 6.0
DEFAULT_MONITORING_POLL_SECONDS = 60.0
DEFAULT_MAX_UPLOAD_MB = 10
DEFAULT_DATA_RETENTION_DAYS = 7
DEFAULT_LLM_DATA_POLICY = "no_training"
DEFAULT_LLM_CONNECT_TIMEOUT_SECONDS = 5.0
DEFAULT_LLM_HEALTHCHECK_TIMEOUT_SECONDS = 5.0
DEFAULT_WORKER_POLL_SECONDS = 2.0
DEV_JWT_SECRET = "dev-only-change-me-minimal-32-karakter"


def _env_file() -> Path:
    return BACKEND_DIR / ".env"


def resolve_database_url(raw: str) -> str:
    """Jadikan path SQLite relatif stabil terhadap folder ``backend/``."""
    if not raw.startswith(SQLITE_URL_PREFIX):
        return raw
    raw_path = raw[len(SQLITE_URL_PREFIX) :]
    if not raw_path or raw_path == ":memory:" or raw_path.startswith("file:"):
        return raw
    path = Path(raw_path)
    if path.is_absolute():
        return raw
    resolved = (BACKEND_DIR / path).resolve()
    return f"{SQLITE_URL_PREFIX}{resolved.as_posix()}"


def ensure_database_directory(database_url: str) -> None:
    """Buat direktori induk SQLite berbasis berkas sebelum koneksi pertama."""
    if not database_url.startswith(SQLITE_URL_PREFIX):
        return
    raw_path = database_url[len(SQLITE_URL_PREFIX) :]
    if not raw_path or raw_path == ":memory:" or raw_path.startswith("file:"):
        return
    Path(raw_path).expanduser().parent.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class Settings:
    """Nilai konfigurasi yang sudah diparse dan divalidasi."""

    database_url: str
    jwt_secret: str
    jwt_expires_minutes: int
    cors_origins: tuple[str, ...]
    demo_password: str
    app_env: str
    sse_heartbeat_seconds: float
    event_payload_max_bytes: int
    event_message_max: int
    sse_poll_seconds: float = DEFAULT_EVENT_POLL_SECONDS
    event_batch_limit: int = DEFAULT_EVENT_BATCH_LIMIT
    login_rate_limit_per_minute: int = DEFAULT_LOGIN_RATE_LIMIT
    share_rate_limit_per_minute: int = DEFAULT_SHARE_RATE_LIMIT
    public_app_url: str = DEFAULT_PUBLIC_APP_URL
    crossref_mailto: str = ""
    openalex_mailto: str = ""
    openalex_api_key: str = ""
    metadata_cache_dir: str = ""
    monitoring_enabled: bool = False
    monitoring_interval_hours: float = DEFAULT_MONITORING_INTERVAL_HOURS
    monitoring_poll_seconds: float = DEFAULT_MONITORING_POLL_SECONDS
    worker_enabled: bool = False
    worker_poll_seconds: float = DEFAULT_WORKER_POLL_SECONDS
    max_upload_mb: int = DEFAULT_MAX_UPLOAD_MB
    data_retention_days: int = DEFAULT_DATA_RETENTION_DAYS
    llm_data_policy: str = DEFAULT_LLM_DATA_POLICY
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    storage_root: str = ""

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def llm_enabled(self) -> bool:
        """Penyedia model aktif hanya bila URL, kunci, dan nama model lengkap."""
        return bool(self.llm_base_url and self.llm_api_key and self.llm_model)


def _split_origins(raw: str) -> tuple[str, ...]:
    return tuple(origin.strip() for origin in raw.split(",") if origin.strip())


def load_settings(environ: dict[str, str] | None = None) -> Settings:
    """Baca konfigurasi; ``environ`` dipakai uji tanpa menyentuh berkas .env."""
    if environ is None:
        load_dotenv(_env_file(), override=False)
        source = os.environ
    else:
        source = environ

    app_env = source.get("APP_ENV", "development")
    jwt_secret = source.get("JWT_SECRET", DEV_JWT_SECRET)
    if jwt_secret == DEV_JWT_SECRET and app_env.lower() != "development":
        # Kunci contoh tertulis di repo; hanya boleh hidup di mesin pengembang.
        raise RuntimeError(
            "JWT_SECRET wajib diisi kecuali APP_ENV=development. "
            "Jangan andalkan nilai contoh di luar pengembangan lokal."
        )
    if app_env.lower() == "production" and len(jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET production wajib diisi minimal 32 karakter")

    return Settings(
        database_url=resolve_database_url(source.get("DATABASE_URL", DEFAULT_DATABASE_URL)),
        jwt_secret=jwt_secret,
        jwt_expires_minutes=int(source.get("JWT_EXPIRES_MINUTES", DEFAULT_JWT_EXPIRES_MINUTES)),
        cors_origins=_split_origins(
            source.get("CORS_ORIGINS", "http://localhost:3000"),
        ),
        demo_password=source.get("DEMO_PASSWORD", ""),
        app_env=app_env,
        sse_heartbeat_seconds=float(source.get("SSE_HEARTBEAT_SECONDS", DEFAULT_HEARTBEAT_SECONDS)),
        event_payload_max_bytes=int(
            source.get("EVENT_PAYLOAD_MAX_BYTES", DEFAULT_PAYLOAD_MAX_BYTES)
        ),
        event_message_max=int(source.get("EVENT_MESSAGE_MAX", DEFAULT_EVENT_MESSAGE_MAX)),
        sse_poll_seconds=float(source.get("SSE_POLL_SECONDS", DEFAULT_EVENT_POLL_SECONDS)),
        event_batch_limit=int(source.get("EVENT_BATCH_LIMIT", DEFAULT_EVENT_BATCH_LIMIT)),
        login_rate_limit_per_minute=int(
            source.get("LOGIN_RATE_LIMIT_PER_MINUTE", DEFAULT_LOGIN_RATE_LIMIT)
        ),
        share_rate_limit_per_minute=int(
            source.get("SHARE_RATE_LIMIT_PER_MINUTE", DEFAULT_SHARE_RATE_LIMIT)
        ),
        public_app_url=(
            source.get(
                "PUBLIC_APP_URL",
                source.get("FRONTEND_URL", DEFAULT_PUBLIC_APP_URL),
            ).rstrip("/")
            or DEFAULT_PUBLIC_APP_URL
        ),
        crossref_mailto=source.get("CROSSREF_MAILTO", ""),
        openalex_mailto=source.get("OPENALEX_MAILTO", ""),
        openalex_api_key=source.get("OPENALEX_API_KEY", ""),
        metadata_cache_dir=source.get("METADATA_CACHE_DIR", ""),
        monitoring_enabled=_env_bool(source.get("MONITORING_ENABLED", "false")),
        monitoring_interval_hours=float(
            source.get("MONITORING_INTERVAL_HOURS", DEFAULT_MONITORING_INTERVAL_HOURS)
        ),
        monitoring_poll_seconds=float(
            source.get("MONITORING_POLL_SECONDS", DEFAULT_MONITORING_POLL_SECONDS)
        ),
        worker_enabled=_env_bool(source.get("WORKER_ENABLED", "false")),
        worker_poll_seconds=float(source.get("WORKER_POLL_SECONDS", DEFAULT_WORKER_POLL_SECONDS)),
        max_upload_mb=int(source.get("MAX_UPLOAD_MB", DEFAULT_MAX_UPLOAD_MB)),
        data_retention_days=int(source.get("DATA_RETENTION_DAYS", DEFAULT_DATA_RETENTION_DAYS)),
        llm_data_policy=source.get("LLM_DATA_POLICY", DEFAULT_LLM_DATA_POLICY).strip().lower(),
        llm_base_url=source.get("LLM_BASE_URL", "").strip().rstrip("/"),
        llm_api_key=source.get("LLM_API_KEY", "").strip(),
        llm_model=source.get("LLM_MODEL", "").strip(),
        storage_root=source.get("STORAGE_ROOT", ""),
    )


def _env_bool(raw: str) -> bool:
    """Terima ``1``/``true``/``ya`` sebagai benar; sisanya salah."""
    return raw.strip().lower() in {"1", "true", "ya", "yes", "on"}
