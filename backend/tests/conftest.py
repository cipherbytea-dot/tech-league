"""Perkakas uji: tape respons, transport palsu, dan aplikasi tanpa jaringan."""

from __future__ import annotations

import json
import socket
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db.base import Base
from app.db.models import (
    Document,
    DocumentKind,
    Project,
    ProjectStatus,
    Role,
    Run,
    RunEvent,
    RunStatus,
    User,
)
from app.main import create_app
from app.services.security import create_access_token, hash_password

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"
FROZEN_NOW = "2026-12-13T08:30:00Z"
TEST_PASSWORD = "rahasia123"
TEST_SECRET = "test-secret-jangan-dipakai-produksi"
PASSWORD_HASH = hash_password(TEST_PASSWORD)


def block_external_network(monkeypatch: pytest.MonkeyPatch, message: str) -> None:
    """Blokir jaringan luar; loopback tetap boleh untuk event loop Windows."""
    original_connect = socket.socket.connect
    original_create_connection = socket.create_connection
    loopback = {"127.0.0.1", "::1", "localhost"}

    def is_loopback(address: object) -> bool:
        return isinstance(address, tuple) and len(address) >= 1 and address[0] in loopback

    def guarded_connect(self: socket.socket, address: object) -> None:
        if is_loopback(address):
            return original_connect(self, address)
        raise AssertionError(message)

    def guarded_create_connection(
        address: tuple[str, int], *args: object, **kwargs: object
    ) -> socket.socket:
        if is_loopback(address):
            return original_create_connection(address, *args, **kwargs)
        raise AssertionError(message)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)


def load_tape(relative: str) -> dict[str, Any]:
    """Baca satu tape sintetis dari ``fixtures/api``."""
    return json.loads((FIXTURES / relative).read_text(encoding="utf-8"))


def tape_response(relative: str) -> httpx.Response:
    """Ubah tape menjadi respons httpx dengan status dan badan aslinya."""
    tape = load_tape(relative)
    return httpx.Response(
        status_code=tape["response"]["status"],
        json=tape["response"]["body"],
    )


def tape_handler(
    relative: str,
    calls: list[httpx.Request] | None = None,
) -> Callable[[httpx.Request], httpx.Response]:
    """Handler MockTransport yang selalu membalas satu tape."""

    def handler(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(request)
        return tape_response(relative)

    return handler


def mock_client(
    handler: Callable[[httpx.Request], httpx.Response],
) -> httpx.AsyncClient:
    """Klien httpx dengan transport palsu, tanpa soket keluar."""
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


class Dataset:
    """Data uji yang dibuat sekali per aplikasi."""

    def __init__(
        self,
        owner: User,
        outsider: User,
        project: Project,
        run: Run,
        terminal_run: Run,
        draft_doc: Document,
    ) -> None:
        self.owner = owner
        self.outsider = outsider
        self.project = project
        self.run = run
        self.terminal_run = terminal_run
        self.draft_doc = draft_doc


def test_settings(
    database_url: str,
    *,
    storage_root: str = "",
    data_retention_days: int = 7,
) -> Settings:
    """Konfigurasi uji tanpa membaca .env dan tanpa rahasia nyata."""
    return Settings(
        database_url=database_url,
        jwt_secret=TEST_SECRET,
        jwt_expires_minutes=60,
        cors_origins=("http://localhost:3000",),
        demo_password=TEST_PASSWORD,
        app_env="test",
        sse_heartbeat_seconds=0.05,
        event_payload_max_bytes=4096,
        event_message_max=300,
        sse_poll_seconds=0.02,
        event_batch_limit=200,
        login_rate_limit_per_minute=10,
        data_retention_days=data_retention_days,
        storage_root=storage_root,
        worker_enabled=False,
    )


async def seed_dataset(session: AsyncSession) -> Dataset:
    """Isi pengguna, proyek, run aktif, dan run terminal untuk uji."""
    owner = User(
        id=uuid.uuid4(),
        email="peneliti@telisik.example",
        password_hash=PASSWORD_HASH,
        full_name="Rani Peneliti",
        role=Role.PENELITI,
        institution="Universitas Contoh",
    )
    outsider = User(
        id=uuid.uuid4(),
        email="lain@telisik.example",
        password_hash=PASSWORD_HASH,
        full_name="Pengguna Lain",
        role=Role.PENELITI,
        institution="Universitas Lain",
    )
    session.add_all([owner, outsider])
    await session.flush()

    now = datetime.now(UTC)
    project = Project(
        id=uuid.uuid4(),
        owner_id=owner.id,
        title="Proposal Uji Panel",
        scheme_code="PDP-2026",
        scheme_name="Penelitian Dosen Pemula (2026)",
        institution="Universitas Contoh",
        deadline_at=now + timedelta(days=10),
        status=ProjectStatus.CHECKING,
        goal="Periksa proposal uji.",
        data_consent_at=now - timedelta(hours=1),
        retention_expires_at=now + timedelta(days=7),
        created_at=now,
        updated_at=now,
    )
    session.add(project)
    await session.flush()

    plan = [
        {"step": 1, "action": "measure_format", "label": "Ukur format", "status": "done"},
        {
            "step": 2,
            "action": "query_crossref",
            "label": "Verifikasi pustaka",
            "status": "running",
        },
    ]
    run = Run(
        id=uuid.uuid4(),
        project_id=project.id,
        goal="Periksa proposal uji.",
        status=RunStatus.RUNNING,
        plan=plan,
        penggugur_open=3,
        catatan_open=5,
        readiness_score=15,
        created_by=owner.id,
        started_at=now,
        created_at=now,
    )
    terminal_run = Run(
        id=uuid.uuid4(),
        project_id=project.id,
        goal="Periksa proposal uji, versi selesai.",
        status=RunStatus.COMPLETED,
        plan=plan,
        penggugur_open=0,
        catatan_open=0,
        readiness_score=100,
        created_by=owner.id,
        started_at=now - timedelta(minutes=5),
        finished_at=now - timedelta(minutes=4),
        created_at=now - timedelta(minutes=5),
    )
    session.add_all([run, terminal_run])
    await session.flush()

    session.add_all(
        [
            RunEvent(
                run_id=run.id,
                seq=1,
                type="plan",
                payload={"step": 1, "status": "running"},
                created_at=now,
            ),
            RunEvent(
                run_id=run.id,
                seq=2,
                type="tool_call",
                tool_name="measure_format",
                message="Mengukur format.",
                payload={},
                created_at=now,
            ),
            RunEvent(
                run_id=run.id,
                seq=3,
                type="tool_result",
                tool_name="measure_format",
                message="Format terukur.",
                payload={
                    "status": "ok",
                    "duration_ms": 120,
                    "progress": {"checked_refs": 1, "total_refs": 15},
                    "eta_seconds": 10,
                },
                created_at=now,
            ),
            RunEvent(
                run_id=terminal_run.id,
                seq=1,
                type="status",
                message="Pemeriksaan selesai.",
                payload={"status": "completed"},
                created_at=now - timedelta(minutes=4),
            ),
        ]
    )
    # Tambah dokumen draf untuk uji
    draft_doc = Document(
        id=uuid.uuid4(),
        project_id=project.id,
        kind=DocumentKind.DRAFT,
        version_label="v1",
        original_filename="proposal_v1.docx",
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        size_bytes=1024,
        sha256="a" * 64,
        storage_key=f"projects/{project.id}/draft/proposal_v1.docx",
        page_count=10,
        uploaded_by=owner.id,
        created_at=now,
    )
    run.base_document_id = draft_doc.id
    session.add(draft_doc)
    await session.commit()
    return Dataset(owner, outsider, project, run, terminal_run, draft_doc)


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    """URL basis data SQLite sementara."""
    return f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
async def app(tmp_path: Path, database_url: str) -> AsyncIterator[Any]:
    """Aplikasi dengan basis data SQLite sementara dan data uji."""
    database_url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    application = create_app(test_settings(database_url, storage_root=str(tmp_path / "documents")))
    async with application.state.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with application.state.session_factory() as session:
        application.state.dataset = await seed_dataset(session)
    dataset = application.state.dataset
    draft_path = Path(application.state.settings.storage_root) / dataset.draft_doc.storage_key
    draft_path.parent.mkdir(parents=True, exist_ok=True)
    draft_path.write_bytes((FIXTURES / "drafts" / "proposal_fiktif_v1.docx").read_bytes())
    yield application
    await application.state.engine.dispose()


@pytest.fixture
async def client(app: Any) -> AsyncIterator[httpx.AsyncClient]:
    """Klien HTTP yang memanggil aplikasi langsung tanpa soket."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as http_client:
        yield http_client


def auth_headers(app: Any, user: User) -> dict[str, str]:
    """Header Bearer untuk pengguna uji."""
    token, _expires = create_access_token(user, app.state.settings)
    return {"Authorization": f"Bearer {token}"}
