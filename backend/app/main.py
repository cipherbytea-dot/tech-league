"""Titik masuk FastAPI Telisik."""

from __future__ import annotations

import asyncio
import os
import uuid
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager, suppress
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.engine import make_url

from app.agent.graph import build_agent_graph
from app.api.errors import install_error_handlers
from app.api.routes import (
    approvals,
    artifacts,
    audit,
    auth,
    documents,
    findings,
    meta,
    monitoring,
    projects,
    references,
    revisions,
    rulesets,
    runs,
    share,
)
from app.config import Settings, load_settings
from app.db.session import (
    build_engine,
    build_session_factory,
    enable_sqlite_foreign_keys,
)
from app.middleware.auth_refresh import REFRESHED_TOKEN_HEADER, auth_refresh_middleware
from app.services.cache import build_default_cache
from app.services.doaj import DoajClient
from app.services.job_worker import worker_loop
from app.services.monitoring import build_crossref_client, monitoring_loop
from app.services.openalex import OpenAlexClient
from app.services.rate_limit import SlidingWindowLimiter
from app.services.retention import retention_loop
from app.services.run_events import RunEventBroker

API_PREFIX = "/api/v1"
RATE_LIMIT_WINDOW_SECONDS = 60.0

# Jejak LangSmith dimatikan paksa: state graf memuat judul temuan dan tidak boleh
# keluar ke layanan pihak ketiga (AGENTS.md §5).
os.environ["LANGSMITH_TRACING"] = "false"


def _prepare_sqlite_directory(database_url: str) -> None:
    """Buat direktori berkas SQLite agar koneksi pertama tidak gagal."""
    prefix = "sqlite+aiosqlite:///"
    if not database_url.startswith(prefix):
        return
    raw_path = database_url[len(prefix) :]
    if not raw_path or raw_path == ":memory:" or raw_path.startswith("file:"):
        return
    Path(raw_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def _psycopg_url(database_url: str) -> str:
    """Ubah URL SQLAlchemy PostgreSQL menjadi URL libpq untuk checkpointer."""
    url = make_url(database_url).set(drivername="postgresql")
    return url.render_as_string(hide_password=False)


@asynccontextmanager
async def _postgres_checkpointer(database_url: str) -> AsyncIterator[Any]:
    """Buka checkpointer PostgreSQL LangGraph dan siapkan tabelnya."""
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

    async with AsyncPostgresSaver.from_conn_string(_psycopg_url(database_url)) as saver:
        await saver.setup()
        yield saver


def _build_metadata_clients(resolved: Settings) -> tuple[Any, Any]:
    """Bangun klien OpenAlex dan DOAJ dengan cache metadata bersama konfigurasi."""
    cache_dir = resolved.metadata_cache_dir or None
    openalex = OpenAlexClient(
        mailto=resolved.openalex_mailto,
        api_key=resolved.openalex_api_key or None,
        cache=build_default_cache(cache_dir),
    )
    doaj = DoajClient(cache=build_default_cache(cache_dir))
    return openalex, doaj


async def _close_metadata_clients(*clients: Any) -> None:
    """Tutup klien HTTP metadata dengan tetap menutup sisanya bila satu gagal."""
    for client in clients:
        try:
            await client.aclose()
        except Exception:  # noqa: BLE001 - penutupan saat shutdown tidak boleh memblokir
            pass


def create_app(settings: Settings | None = None) -> FastAPI:
    """Rakit aplikasi; ``settings`` dapat diganti uji tanpa variabel lingkungan."""
    resolved = settings or load_settings()
    _prepare_sqlite_directory(resolved.database_url)

    engine = build_engine(resolved.database_url)
    enable_sqlite_foreign_keys(engine)
    session_factory = build_session_factory(engine)
    broker = RunEventBroker()
    crossref = build_crossref_client(resolved)
    openalex, doaj = _build_metadata_clients(resolved)
    login_limiter = SlidingWindowLimiter(
        resolved.login_rate_limit_per_minute,
        RATE_LIMIT_WINDOW_SECONDS,
    )
    share_limiter = SlidingWindowLimiter(
        resolved.share_rate_limit_per_minute,
        RATE_LIMIT_WINDOW_SECONDS,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        scheduler: asyncio.Task[None] | None = None
        worker_task: asyncio.Task[None] | None = None
        async with AsyncExitStack() as stack:
            if resolved.database_url.startswith("postgresql"):
                checkpointer = await stack.enter_async_context(
                    _postgres_checkpointer(resolved.database_url)
                )
                _app.state.agent_graph = build_agent_graph(
                    session_factory,
                    checkpointer=checkpointer,
                    storage_root=resolved.storage_root or None,
                    settings=resolved,
                )
            else:
                checkpointer = getattr(_app.state.agent_graph, "checkpointer", None)
            retention_task = asyncio.create_task(
                retention_loop(
                    session_factory,
                    storage_root=resolved.storage_root or None,
                    checkpointer=checkpointer,
                )
            )
            if resolved.monitoring_enabled:
                scheduler = asyncio.create_task(
                    monitoring_loop(
                        session_factory,
                        crossref,
                        poll_seconds=resolved.monitoring_poll_seconds,
                        interval_hours=resolved.monitoring_interval_hours,
                    )
                )
            if resolved.worker_enabled:
                worker_task = asyncio.create_task(
                    worker_loop(
                        session_factory,
                        graph=_app.state.agent_graph,
                        broker=broker,
                        storage_root=resolved.storage_root or None,
                        crossref=crossref,
                        openalex=openalex,
                        doaj=doaj,
                        settings=resolved,
                        poll_seconds=resolved.worker_poll_seconds,
                    )
                )
            try:
                yield
            finally:
                for task in (worker_task, scheduler, retention_task):
                    if task is None:
                        continue
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task
                await _close_metadata_clients(crossref, openalex, doaj)
                await engine.dispose()

    app = FastAPI(title="Telisik API", version="0.1.0", lifespan=lifespan)
    app.state.settings = resolved
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.broker = broker
    app.state.crossref = crossref
    app.state.openalex = openalex
    app.state.doaj = doaj
    app.state.login_limiter = login_limiter
    app.state.share_limiter = share_limiter
    app.state.agent_graph = build_agent_graph(
        session_factory,
        storage_root=resolved.storage_root or None,
        settings=resolved,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved.cors_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Idempotency-Key",
            "Last-Event-ID",
            "X-Request-ID",
        ],
        expose_headers=["X-Request-ID", REFRESHED_TOKEN_HEADER],
    )

    @app.middleware("http")
    async def _request_id(request: Request, call_next: Any) -> Any:
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    app.middleware("http")(auth_refresh_middleware)

    install_error_handlers(app)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        database_ok = await _database_ok(app)
        return {
            "status": "ok" if database_ok else "degraded",
            "version": app.version,
            "database": "ok" if database_ok else "down",
        }

    for router in (
        approvals.router,
        auth.router,
        projects.router,
        documents.router,
        findings.router,
        revisions.router,
        artifacts.router,
        audit.router,
        references.router,
        monitoring.router,
        runs.router,
        rulesets.router,
        share.router,
        meta.router,
    ):
        app.include_router(router, prefix=API_PREFIX)

    return app


async def _database_ok(app: FastAPI) -> bool:
    """Periksa koneksi basis data tanpa melempar galat ke pemanggil."""
    try:
        async with app.state.engine.connect() as connection:
            await connection.execute(sa.text("SELECT 1"))
    except Exception:  # noqa: BLE001 - pemeriksaan kesehatan tidak boleh gagal
        return False
    return True


app = create_app()
