"""Uji alur Buat Proyek 2.8: proyek, consent, unggah dokumen, dan mulai run.

Semua deterministik tanpa jaringan. Berkas uji berasal dari fixtures sintetis.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import FIXTURES, auth_headers
from httpx import AsyncClient

from app.api.deps import get_now
from app.db.models import (
    Document,
    DocumentKind,
    ExtractionStrategy,
    Project,
    ProjectStatus,
    ProposalType,
    Ruleset,
    RulesetStatus,
    Run,
    RunEvent,
    RunStatus,
)

DRAFT_BYTES = (FIXTURES / "drafts" / "proposal_fiktif_v1.docx").read_bytes()
GUIDE_BYTES = (FIXTURES / "guides" / "panduan_proposal_pemula_2027_fiktif.pdf").read_bytes()
DEADLINE = "2027-06-30T23:59:00+07:00"
CREATE_PAYLOAD = {
    "title": "Proposal Uji",
    "scheme_code": "HIBAT-2027",
    "scheme_name": "Penelitian Pemula 2027",
    "institution": "Universitas Contoh",
    "deadline_at": DEADLINE,
    "citation_style": "apa",
}
UPLOAD_KEY = "kunci-unggah-dokumen-0001"


async def _await_background_tasks(app: Any) -> None:
    """Tunggu eksekusi graf latar belakang selesai agar uji deterministik."""
    tasks = list(getattr(app.state, "background_tasks", set()))
    if tasks:
        await asyncio.gather(*tasks)


@pytest.fixture(autouse=True)
def _tanpa_jaringan_referensi(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ganti verifikasi referensi dengan no-op agar uji tidak memanggil sumber luar."""

    async def fake_verify(*_args: Any, **_kwargs: Any) -> int:
        return 0

    monkeypatch.setattr("app.agent.graph.verify_references", fake_verify)


async def _add_ruleset(
    app: Any,
    *,
    scheme_code: str = "HIBAT-2027",
    institution: str = "Universitas Contoh",
    year: int = 2027,
    status: RulesetStatus = RulesetStatus.ACTIVE,
    deadline_at: datetime | None = None,
    proposal_type: ProposalType = ProposalType.PENELITIAN,
) -> Ruleset:
    ruleset = Ruleset(
        id=uuid.uuid4(),
        scheme_code=scheme_code,
        institution=institution,
        year=year,
        version=1,
        name=f"Pustaka {scheme_code}",
        status=status,
        extraction_strategy=ExtractionStrategy.STRUCTURED,
        deadline_at=deadline_at,
        proposal_type=proposal_type,
    )
    async with app.state.session_factory() as session:
        session.add(ruleset)
        await session.commit()
    return ruleset


async def _create_project(
    app: Any,
    client: AsyncClient,
    *,
    consent: bool = True,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    owner = app.state.dataset.owner
    response = await client.post(
        "/api/v1/projects",
        json=payload or CREATE_PAYLOAD,
        headers=auth_headers(app, owner),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    if consent:
        consent_response = await client.post(
            f"/api/v1/projects/{body['id']}/consent",
            json={"accepted": True},
            headers=auth_headers(app, owner),
        )
        assert consent_response.status_code == 200
    return body


async def _upload(
    app: Any,
    client: AsyncClient,
    project_id: str,
    *,
    kind: str = "draft",
    filename: str = "proposal_v1.docx",
    content: bytes = DRAFT_BYTES,
    version_label: str | None = "v1",
    key: str = UPLOAD_KEY,
) -> Any:
    data: dict[str, str] = {"kind": kind}
    if version_label is not None:
        data["version_label"] = version_label
    headers = auth_headers(app, app.state.dataset.owner)
    headers["Idempotency-Key"] = key
    return await client.post(
        f"/api/v1/projects/{project_id}/documents",
        data=data,
        files={"file": (filename, content)},
        headers=headers,
    )


@pytest.mark.asyncio
async def test_buat_proyek_mengembalikan_draft_dan_peringatan_ruleset(
    app: Any,
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/v1/projects",
        json=CREATE_PAYLOAD,
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "draft"
    assert body["title"] == "Proposal Uji"
    assert body["deadline_at"] == "2027-06-30T16:59:00Z"
    assert body["deadline_label"] == "30 Jun 2027, 23.59 WIB"
    assert "reviewer" not in body
    assert body["data_consent_at"] is None
    assert body["latest_run_id"] is None
    assert body["warnings"] == [
        {
            "code": "RULESET_MISSING",
            "message": "Pustaka aturan belum tersedia; unggah panduan untuk membangunnya.",
        }
    ]


@pytest.mark.asyncio
async def test_citation_style_default_auto_dan_tersimpan(
    app: Any,
    client: AsyncClient,
) -> None:
    payload = dict(CREATE_PAYLOAD)
    payload.pop("citation_style")
    response = await client.post(
        "/api/v1/projects",
        json=payload,
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    async with app.state.session_factory() as session:
        project = await session.get(Project, uuid.UUID(response.json()["id"]))
        assert project is not None
        assert project.citation_style.value == "auto"


@pytest.mark.asyncio
async def test_buat_proyek_dengan_ruleset_aktif_tanpa_peringatan(
    app: Any,
    client: AsyncClient,
) -> None:
    await _add_ruleset(app)
    response = await client.post(
        "/api/v1/projects",
        json=CREATE_PAYLOAD,
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    assert response.json()["warnings"] == []


@pytest.mark.asyncio
async def test_buat_proyek_tanpa_judul_ditolak_validasi(
    app: Any,
    client: AsyncClient,
) -> None:
    payload = dict(CREATE_PAYLOAD)
    payload["title"] = "   "
    response = await client.post(
        "/api/v1/projects",
        json=payload,
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_consent_menolak_false_dan_menyetel_masa_simpan(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client, consent=False)
    headers = auth_headers(app, app.state.dataset.owner)

    declined = await client.post(
        f"/api/v1/projects/{project['id']}/consent",
        json={"accepted": False},
        headers=headers,
    )
    accepted = await client.post(
        f"/api/v1/projects/{project['id']}/consent",
        json={"accepted": True},
        headers=headers,
    )

    assert declined.status_code == 400
    assert declined.json()["error"]["code"] == "CONSENT_DECLINED"
    assert accepted.status_code == 200
    body = accepted.json()
    start = datetime.fromisoformat(body["data_consent_at"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(body["retention_expires_at"].replace("Z", "+00:00"))
    assert end - start == timedelta(days=7)


@pytest.mark.asyncio
async def test_consent_oleh_pengguna_lain_ditolak(app: Any, client: AsyncClient) -> None:
    project = await _create_project(app, client, consent=False)
    response = await client.post(
        f"/api/v1/projects/{project['id']}/consent",
        json={"accepted": True},
        headers=auth_headers(app, app.state.dataset.outsider),
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_unggah_dokumen_tanpa_consent_ditolak(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client, consent=False)
    response = await _upload(app, client, project["id"])

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONSENT_REQUIRED"


@pytest.mark.asyncio
async def test_unggah_dokumen_memperpanjang_masa_simpan_proyek(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    consent = await client.get(
        f"/api/v1/projects/{project['id']}",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    consent_retention = consent.json()["retention_expires_at"]
    clock = datetime(2027, 1, 2, 8, 30, tzinfo=UTC)
    app.dependency_overrides[get_now] = lambda: clock + timedelta(hours=1)
    try:
        uploaded = await _upload(app, client, project["id"])
        detail = await client.get(
            f"/api/v1/projects/{project['id']}",
            headers=auth_headers(app, app.state.dataset.owner),
        )
    finally:
        app.dependency_overrides.pop(get_now, None)

    assert uploaded.status_code == 201
    retention = datetime.fromisoformat(detail.json()["retention_expires_at"].replace("Z", "+00:00"))
    assert retention == clock + timedelta(hours=1, days=7)
    assert detail.json()["retention_expires_at"] != consent_retention


@pytest.mark.asyncio
async def test_unggah_draf_menyimpan_berkas_dan_ringkasan_dokumen(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    response = await _upload(app, client, project["id"])

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["kind"] == "draft"
    assert body["version_label"] == "v1"
    assert body["original_filename"] == "proposal_v1.docx"
    assert body["mime_type"] == (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert body["size_bytes"] == len(DRAFT_BYTES)
    assert body["storage_key"].startswith(f"projects/{project['id']}/draft/")
    storage_path = Path(app.state.settings.storage_root) / body["storage_key"]
    assert storage_path.read_bytes() == DRAFT_BYTES

    detail = await client.get(
        f"/api/v1/projects/{project['id']}",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert detail.json()["documents"][0]["id"] == body["id"]
    listed = await client.get(
        f"/api/v1/projects/{project['id']}/documents",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["version_label"] == "v1"


@pytest.mark.asyncio
async def test_unggah_idempoten_memutar_ulang_respons_dan_menolak_konflik(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    first = await _upload(app, client, project["id"])
    replay = await _upload(app, client, project["id"])
    conflict = await _upload(
        app,
        client,
        project["id"],
        content=GUIDE_BYTES,
        filename="proposal_lain.pdf",
    )

    assert first.status_code == 201
    assert replay.status_code == 201
    assert replay.json()["id"] == first.json()["id"]
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    async with app.state.session_factory() as session:
        count = await session.scalar(
            sa.select(sa.func.count())
            .select_from(Document)
            .where(Document.project_id == uuid.UUID(project["id"]))
        )
    assert count == 1


@pytest.mark.asyncio
async def test_unggah_berkas_identik_dengan_kunci_baru_ditolak_duplikat(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    first = await _upload(app, client, project["id"])
    second = await _upload(
        app,
        client,
        project["id"],
        version_label="v2",
        key="kunci-unggah-dokumen-0002",
    )

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "DUPLICATE_DOCUMENT"


@pytest.mark.asyncio
async def test_unggah_validasi_ekstensi_magic_dan_version(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    unsupported = await _upload(
        app,
        client,
        project["id"],
        filename="proposal.txt",
        key="kunci-unggah-ekstensi-0001",
    )
    unreadable = await _upload(
        app,
        client,
        project["id"],
        filename="proposal.pdf",
        content=b"bukan pdf",
        key="kunci-unggah-magic-0001",
    )
    missing_version = await _upload(
        app,
        client,
        project["id"],
        version_label=None,
        key="kunci-unggah-versi-0001",
    )

    assert unsupported.status_code == 415
    assert unsupported.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert unreadable.status_code == 422
    assert unreadable.json()["error"]["code"] == "FILE_UNREADABLE"
    assert missing_version.status_code == 400
    assert missing_version.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_unggah_melebihi_batas_ukuran_ditolak(app: Any, client: AsyncClient) -> None:
    project = await _create_project(app, client)
    original = app.state.settings
    app.state.settings = replace(original, max_upload_mb=1)
    try:
        response = await _upload(
            app,
            client,
            project["id"],
            content=b"x" * (1024 * 1024 + 1),
        )
    finally:
        app.state.settings = original

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"


@pytest.mark.asyncio
async def test_unggah_ditolak_saat_kebijakan_data_synthetic_only(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    original = app.state.settings
    app.state.settings = replace(original, llm_data_policy="synthetic_only")
    try:
        response = await _upload(app, client, project["id"])
    finally:
        app.state.settings = original

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "DATA_POLICY_RESTRICTED"


@pytest.mark.asyncio
async def test_unduh_dokumen_hanya_pemilik_dan_isi_sama(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    uploaded = await _upload(app, client, project["id"])
    document_id = uploaded.json()["id"]

    owner_download = await client.get(
        f"/api/v1/documents/{document_id}/file",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    outsider_download = await client.get(
        f"/api/v1/documents/{document_id}/file",
        headers=auth_headers(app, app.state.dataset.outsider),
    )

    assert owner_download.status_code == 200
    assert owner_download.content == DRAFT_BYTES
    assert outsider_download.status_code == 403


@pytest.mark.asyncio
async def test_mulai_run_tanpa_consent_ditolak(app: Any, client: AsyncClient) -> None:
    project = await _create_project(app, client, consent=False)
    response = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json={"goal": "Periksa proposal saya."},
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONSENT_REQUIRED"


@pytest.mark.asyncio
async def test_mulai_run_tanpa_dokumen_melaporkan_kekurangan(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    response = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json={"goal": "Periksa proposal saya."},
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 409
    body = response.json()
    assert body["error"]["code"] == "MISSING_DOCUMENTS"
    assert set(body["error"]["details"]["missing"]) == {"draft", "guide"}


@pytest.mark.asyncio
async def test_mulai_run_menjadwalkan_graf_sampai_selesai(
    app: Any,
    client: AsyncClient,
) -> None:
    project = await _create_project(app, client)
    guide = await _upload(
        app,
        client,
        project["id"],
        kind="guide",
        filename="panduan.pdf",
        content=GUIDE_BYTES,
        version_label=None,
        key="kunci-unggah-panduan-0001",
    )
    draft = await _upload(app, client, project["id"])
    assert guide.status_code == 201
    response = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json={
            "goal": "Periksa proposal saya.",
            "guide_document_id": guide.json()["id"],
            "draft_document_id": draft.json()["id"],
        },
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "queued"
    assert body["run_id"]
    run_id = uuid.UUID(body["run_id"])
    async with app.state.session_factory() as session:
        initial = await session.get(Run, run_id)
        initial_events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )
    assert initial is not None and initial.status == RunStatus.QUEUED
    assert initial_events[0].type.value == "status"
    assert initial_events[0].payload["status"] == "queued"

    await _await_background_tasks(app)

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        stored_project = await session.get(Project, uuid.UUID(project["id"]))
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )
    assert run is not None and run.status == RunStatus.COMPLETED
    assert run.finished_at is not None
    assert stored_project is not None and stored_project.status == ProjectStatus.SUBMITTED
    assert events[0].type.value == "status"
    assert events[0].payload["status"] == "queued"
    types = [event.type.value for event in events]
    assert "gate" not in types
    assert not any(
        event.type.value == "status" and event.payload.get("status") == "awaiting_approval"
        for event in events
    )
    plan = {step["action"]: step["status"] for step in (run.plan or [])}
    assert plan["final_approval"] == "done"


@pytest.mark.asyncio
async def test_mulai_run_tanpa_ruleset_membangun_ruleset_dari_panduan(
    app: Any, client: AsyncClient
) -> None:
    """Run tanpa ``ruleset_id`` membangun ruleset dari panduan (celah build_checklist)."""
    project = await _create_project(app, client)
    guide = await _upload(
        app,
        client,
        project["id"],
        kind="guide",
        filename="panduan.pdf",
        content=GUIDE_BYTES,
        version_label=None,
        key="kunci-unggah-panduan-build",
    )
    draft = await _upload(app, client, project["id"])
    assert guide.status_code == 201
    response = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json={
            "goal": "Periksa proposal saya.",
            "guide_document_id": guide.json()["id"],
            "draft_document_id": draft.json()["id"],
        },
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 202
    run_id = uuid.UUID(response.json()["run_id"])
    await _await_background_tasks(app)
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert run is not None
    # Ruleset dibangun dari panduan karena run dimulai tanpa ruleset_id.
    assert run.ruleset_id is not None
    plan = {step["action"]: step["status"] for step in (run.plan or [])}
    assert plan["build_checklist"] == "done"
    assert plan["check_compliance"] == "done"


@pytest.mark.asyncio
async def test_mulai_run_dengan_ruleset_aktif_cocok_tanpa_panduan(
    app: Any,
    client: AsyncClient,
) -> None:
    ruleset = await _add_ruleset(app, deadline_at=datetime(2027, 6, 30, 16, 59, tzinfo=UTC))
    project = await _create_project(app, client)
    draft = await _upload(app, client, project["id"])
    response = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json={
            "goal": "Periksa proposal saya.",
            "ruleset_id": str(ruleset.id),
            "draft_document_id": draft.json()["id"],
        },
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 202
    body = response.json()
    await _await_background_tasks(app)
    async with app.state.session_factory() as session:
        run = await session.get(Run, uuid.UUID(body["run_id"]))
    assert run is not None
    assert run.ruleset_id == ruleset.id


@pytest.mark.asyncio
async def test_mulai_run_saat_run_aktif_ditolak(app: Any, client: AsyncClient) -> None:
    project = await _create_project(app, client)
    draft = await _upload(app, client, project["id"])
    ruleset = await _add_ruleset(app)
    payload = {
        "goal": "Periksa proposal saya.",
        "ruleset_id": str(ruleset.id),
        "draft_document_id": draft.json()["id"],
    }
    headers = auth_headers(app, app.state.dataset.owner)
    first = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json=payload,
        headers=headers,
    )
    assert first.status_code == 202
    await _await_background_tasks(app)
    first_run_id = uuid.UUID(first.json()["run_id"])
    async with app.state.session_factory() as session:
        first_run = await session.get(Run, first_run_id)
        assert first_run is not None
        first_run.status = RunStatus.RUNNING
        await session.commit()
    second = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json=payload,
        headers=headers,
    )

    assert second.status_code == 409
    assert second.json()["error"]["code"] == "RUN_IN_PROGRESS"


@pytest.mark.asyncio
async def test_pemeriksaan_ulang_memakai_draf_terbaru_dan_menjaga_run_lama(
    app: Any, client: AsyncClient
) -> None:
    project = await _create_project(app, client)
    draft = await _upload(app, client, project["id"])
    ruleset = await _add_ruleset(app)
    headers = auth_headers(app, app.state.dataset.owner)
    payload = {
        "goal": "Periksa proposal saya.",
        "ruleset_id": str(ruleset.id),
        "draft_document_id": draft.json()["id"],
    }
    first = await client.post(
        f"/api/v1/projects/{project['id']}/runs", json=payload, headers=headers
    )
    assert first.status_code == 202
    first_run_id = uuid.UUID(first.json()["run_id"])
    await _await_background_tasks(app)

    async with app.state.session_factory() as session:
        first_run = await session.get(Run, first_run_id)
        assert first_run is not None
        first_run.status = RunStatus.COMPLETED
        stored = await session.get(Project, uuid.UUID(project["id"]))
        assert stored is not None
        stored.status = ProjectStatus.SUBMITTED
        revised = await session.scalar(
            sa.select(Document).where(
                Document.project_id == stored.id,
                Document.kind == DocumentKind.DRAFT,
                Document.version_label == "v2",
            )
        )
        if revised is None:
            revised = Document(
                id=uuid.uuid4(),
                project_id=stored.id,
                kind=DocumentKind.DRAFT,
                version_label="v2",
                original_filename="proposal_v2.docx",
                mime_type=(
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                ),
                size_bytes=len(DRAFT_BYTES),
                sha256="b" * 64,
                storage_key=draft.json()["storage_key"],
                uploaded_by=app.state.dataset.owner.id,
                created_at=datetime.now(UTC),
            )
            session.add(revised)
        await session.commit()
        revised_id = revised.id

    rerun = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json={"goal": "Periksa ulang versi terbaru."},
        headers=headers,
    )

    assert rerun.status_code == 202, rerun.text
    second_run_id = uuid.UUID(rerun.json()["run_id"])
    assert second_run_id != first_run_id
    async with app.state.session_factory() as session:
        old_run = await session.get(Run, first_run_id)
        new_run = await session.get(Run, second_run_id)
        run_count = await session.scalar(
            sa.select(sa.func.count())
            .select_from(Run)
            .where(Run.project_id == uuid.UUID(project["id"]))
        )
    assert old_run is not None and old_run.status == RunStatus.COMPLETED
    assert new_run is not None and new_run.base_document_id == revised_id
    assert run_count == 2
    await _await_background_tasks(app)


@pytest.mark.asyncio
async def test_ruleset_list_memuat_deadline_at_dan_label(
    app: Any,
    client: AsyncClient,
) -> None:
    deadline = datetime(2027, 6, 30, 16, 59, tzinfo=UTC)
    await _add_ruleset(app, deadline_at=deadline)

    response = await client.get(
        "/api/v1/rulesets",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["deadline_at"] == "2027-06-30T16:59:00Z"
    assert item["deadline_label"] == "30 Jun 2027, 23.59 WIB"


@pytest.mark.asyncio
async def test_ruleset_tanpa_deadline_mengembalikan_null(
    app: Any,
    client: AsyncClient,
) -> None:
    await _add_ruleset(app)

    response = await client.get(
        "/api/v1/rulesets",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["deadline_at"] is None
    assert item["deadline_label"] is None


@pytest.mark.asyncio
async def test_proposal_type_default_penelitian_dan_tersimpan(
    app: Any,
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/v1/projects",
        json=CREATE_PAYLOAD,
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    assert response.json()["proposal_type"] == "penelitian"
    async with app.state.session_factory() as session:
        project = await session.get(Project, uuid.UUID(response.json()["id"]))
        assert project is not None
        assert project.proposal_type.value == "penelitian"


@pytest.mark.asyncio
async def test_proposal_type_tidak_cocok_dengan_ruleset_ditolak(
    app: Any,
    client: AsyncClient,
) -> None:
    await _add_ruleset(app)
    payload = dict(CREATE_PAYLOAD)
    payload["proposal_type"] = "pengabdian"
    response = await client.post(
        "/api/v1/projects",
        json=payload,
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_proposal_type_cocok_dengan_ruleset_disimpan(
    app: Any,
    client: AsyncClient,
) -> None:
    await _add_ruleset(app, proposal_type=ProposalType.PENGABDIAN)
    payload = dict(CREATE_PAYLOAD)
    payload["proposal_type"] = "pengabdian"
    response = await client.post(
        "/api/v1/projects",
        json=payload,
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["proposal_type"] == "pengabdian"
    assert body["warnings"] == []


@pytest.mark.asyncio
async def test_proposal_type_tidak_dikenal_ditolak(
    app: Any,
    client: AsyncClient,
) -> None:
    payload = dict(CREATE_PAYLOAD)
    payload["proposal_type"] = "bisnis"
    response = await client.post(
        "/api/v1/projects",
        json=payload,
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_buat_proyek_tanpa_skema_gaya_dan_tenggat_berhasil(
    app: Any,
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/v1/projects",
        json={
            "title": "Proposal Tanpa Tenggat",
            "institution": "Universitas Contoh",
        },
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["scheme_code"] == ""
    assert body["scheme_name"] == ""
    assert body["proposal_type"] == "penelitian"
    assert body["deadline_at"] is None
    assert body["deadline_label"] is None
    assert body["days_remaining_wib"] is None
    assert body["deadline_state"] is None
    assert body["warnings"] == [
        {
            "code": "RULESET_MISSING",
            "message": "Pustaka aturan belum tersedia; unggah panduan untuk membangunnya.",
        }
    ]
    async with app.state.session_factory() as session:
        project = await session.get(Project, uuid.UUID(body["id"]))
        assert project is not None
        assert project.citation_style.value == "auto"
        assert project.deadline_at is None


@pytest.mark.asyncio
async def test_buat_proyek_tanpa_skema_cocok_ruleset_lewat_jenis_dan_institusi(
    app: Any,
    client: AsyncClient,
) -> None:
    from app.services.run_view import WIB

    year = datetime.now(UTC).astimezone(WIB).year
    await _add_ruleset(
        app,
        scheme_code="SKEMA-LAIN",
        institution="Universitas Contoh",
        year=year,
    )
    response = await client.post(
        "/api/v1/projects",
        json={
            "title": "Proposal Cocok Jenis",
            "institution": "Universitas Contoh",
            "proposal_type": "penelitian",
        },
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    assert response.json()["warnings"] == []


@pytest.mark.asyncio
async def test_buat_proyek_tanpa_skema_ruleset_jenis_lain_memberi_peringatan(
    app: Any,
    client: AsyncClient,
) -> None:
    from app.services.run_view import WIB

    year = datetime.now(UTC).astimezone(WIB).year
    await _add_ruleset(app, proposal_type=ProposalType.PENGABDIAN, year=year)
    response = await client.post(
        "/api/v1/projects",
        json={
            "title": "Proposal Jenis Beda",
            "institution": "Universitas Contoh",
            "proposal_type": "penelitian",
        },
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    assert response.json()["warnings"][0]["code"] == "RULESET_MISSING"


@pytest.mark.asyncio
async def test_buat_proyek_tanpa_skema_ruleset_tahun_lain_memberi_peringatan(
    app: Any,
    client: AsyncClient,
) -> None:
    from app.services.run_view import WIB

    year = datetime.now(UTC).astimezone(WIB).year
    await _add_ruleset(
        app,
        scheme_code="SKEMA-LAMA",
        institution="Universitas Contoh",
        year=year - 1,
    )
    response = await client.post(
        "/api/v1/projects",
        json={
            "title": "Proposal Tahun Lain",
            "institution": "Universitas Contoh",
            "proposal_type": "penelitian",
        },
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 201
    assert response.json()["warnings"][0]["code"] == "RULESET_MISSING"


@pytest.mark.asyncio
async def test_mulai_run_proyek_tanpa_skema_dan_tenggat_memakai_ruleset_cocok(
    app: Any,
    client: AsyncClient,
) -> None:
    from app.services.run_view import WIB

    year = datetime.now(UTC).astimezone(WIB).year
    ruleset = await _add_ruleset(app, year=year, deadline_at=None)
    project = await _create_project(
        app,
        client,
        payload={
            "title": "Proposal Tanpa Skema",
            "institution": "Universitas Contoh",
            "proposal_type": "penelitian",
        },
    )
    guide = await _upload(
        app,
        client,
        project["id"],
        kind="guide",
        filename="panduan.pdf",
        content=GUIDE_BYTES,
        key="kunci-unggah-panduan-tanpa-skema",
    )
    draft = await _upload(
        app,
        client,
        project["id"],
        key="kunci-unggah-draf-tanpa-skema",
    )
    assert guide.status_code == 201
    assert draft.status_code == 201

    response = await client.post(
        f"/api/v1/projects/{project['id']}/runs",
        json={
            "goal": "Periksa proposal tanpa skema.",
            "draft_document_id": draft.json()["id"],
        },
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 202, response.text
    run_id = uuid.UUID(response.json()["run_id"])
    await _await_background_tasks(app)
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert run is not None
    assert run.ruleset_id == ruleset.id
