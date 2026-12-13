"""Titik masuk FastAPI Telisik."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import install_error_handlers
from app.api.routes import auth, meta, projects, runs
from app.config import Settings, load_settings
from app.db.session import (
    build_engine,
    build_session_factory,
    enable_sqlite_foreign_keys,
)
from app.services.run_events import RunEventBroker

API_PREFIX = "/api/v1"


def _prepare_sqlite_directory(database_url: str) -> None:
    """Buat direktori berkas SQLite agar koneksi pertama tidak gagal."""
    prefix = "sqlite+aiosqlite:///"
    if not database_url.startswith(prefix):
        return
    raw_path = database_url[len(prefix) :]
    if not raw_path or raw_path == ":memory:" or raw_path.startswith("file:"):
        return
    Path(raw_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Rakit aplikasi; ``settings`` dapat diganti uji tanpa variabel lingkungan."""
    resolved = settings or load_settings()
    _prepare_sqlite_directory(resolved.database_url)

    engine = build_engine(resolved.database_url)
    enable_sqlite_foreign_keys(engine)
    session_factory = build_session_factory(engine)
    broker = RunEventBroker()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(title="Telisik API", version="0.1.0", lifespan=lifespan)
    app.state.settings = resolved
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.broker = broker

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved.cors_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type", "Last-Event-ID"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def _request_id(request: Request, call_next: Any) -> Any:
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    install_error_handlers(app)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    for router in (auth.router, projects.router, runs.router, meta.router):
        app.include_router(router, prefix=API_PREFIX)

    return app


app = create_app()
