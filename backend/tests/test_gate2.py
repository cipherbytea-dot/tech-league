"""Uji Gerbang 2 (subfase 4.3): otorisasi peninjau, idempotensi, pengiriman.

Deterministik, tanpa jaringan, tanpa model AI. Seluruh data sintetis.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import auth_headers
from httpx import AsyncClient

from app.agent.graph import build_agent_graph, graph_config
from app.db.models import (
    Approval,
    ApprovalDecision,
    ApprovalTarget,
    Artifact,
    ArtifactKind,
    AuditLog,
    Document,
    DocumentKind,
    Finding,
    FindingStatus,
    Project,
    ProjectStatus,
    Revision,
    RevisionStatus,
    Run,
    RunEvent,
    RunStatus,
    Severity,
)
from app.services.gate2 import pending_gate2
from app.services.idempotency import (
    request_fingerprint,
)
from app.services.package import build_package
from app.tools.send_package import _resolve_recipient

KEY = "kunci-gerbang-2-0001"
MARGIN_PROPOSAL = {"action": "set_margin", "params": {"side": "left", "cm": 3.0}}


def _finding(run_id: uuid.UUID, code: str, severity: Severity, proposal: dict | None) -> Finding:
    return Finding(
        id=uuid.uuid4(),
        run_id=run_id,
        code=code,
        title=f"Temuan {code}",
        description="Deskripsi temuan sintetis.",
        severity=severity,
        confidence="pasti",
        evidence={"guide_page": 2, "draft_page": 3, "excerpt": "2,54 cm"},
        status=FindingStatus.OPEN,
        proposal=proposal,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


async def prepare_gate2(app: Any, *, with_endorsement: bool = True) -> dict[str, Any]:
    """Ubah run uji menjadi ``awaiting_gate2`` dengan revisi siap."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.AWAITING_GATE2
        run.plan = [
            {"step": 1, "action": "check_compliance", "label": "Periksa", "status": "done"},
            {"step": 2, "action": "gate1_review", "label": "Gerbang 1", "status": "done"},
            {"step": 3, "action": "execute_revisions", "label": "Tulis revisi", "status": "done"},
            {"step": 4, "action": "gate2_authorize", "label": "Gerbang 2", "status": "running"},
        ]
        # Temuan sudah diputuskan di Gate 1
        margin = _finding(run.id, "MARGIN_KIRI", Severity.PENGGUGUR, MARGIN_PROPOSAL)
        margin.status = FindingStatus.ACCEPTED
        manual = _finding(run.id, "SITASI_GAYA", Severity.CATATAN, None)
        manual.status = FindingStatus.REJECTED
        session.add_all([margin, manual])
        # Approval Gate 1
        session.add_all(
            [
                Approval(
                    project_id=run.project_id,
                    run_id=run.id,
                    gate=1,
                    actor_id=app.state.dataset.owner.id,
                    actor_role=app.state.dataset.owner.role,
                    target_type=ApprovalTarget.FINDING,
                    target_id=margin.id,
                    decision=ApprovalDecision.ACCEPT,
                    note=None,
                    edited_payload=None,
                    created_at=datetime.now(UTC),
                ),
                Approval(
                    project_id=run.project_id,
                    run_id=run.id,
                    gate=1,
                    actor_id=app.state.dataset.owner.id,
                    actor_role=app.state.dataset.owner.role,
                    target_type=ApprovalTarget.FINDING,
                    target_id=manual.id,
                    decision=ApprovalDecision.REJECT,
                    note=None,
                    edited_payload=None,
                    created_at=datetime.now(UTC),
                ),
            ]
        )
        if with_endorsement:
            session.add(
                Document(
                    id=uuid.uuid4(),
                    project_id=run.project_id,
                    kind=DocumentKind.ENDORSEMENT,
                    version_label=None,
                    original_filename="pengesahan.pdf",
                    mime_type="application/pdf",
                    size_bytes=4,
                    sha256="e" * 64,
                    storage_key=f"projects/{run.project_id}/endorsement/pengesahan.pdf",
                    note="Pengesahan sintetis.",
                    uploaded_by=app.state.dataset.owner.id,
                    created_at=datetime.now(UTC),
                )
            )
        await session.commit()
        run_id = run.id
        margin_id = margin.id
        manual_id = manual.id

    # Invoke graph to reach gate2_authorize checkpoint
    graph = build_agent_graph(
        app.state.session_factory, storage_root=app.state.settings.storage_root or None
    )
    app.state.agent_graph = graph
    await graph.ainvoke({"run_id": str(run_id)}, graph_config(run_id))

    return {"run_id": run_id, "margin": margin_id, "manual": manual_id}


async def post_gate2(
    client: AsyncClient,
    app: Any,
    run_id: uuid.UUID,
    decision: str,
    *,
    key: str = KEY,
    user: Any = None,
    note: str | None = None,
) -> Any:
    return await client.post(
        f"/api/v1/runs/{run_id}/gate2",
        json={"decision": decision, "note": note},
        headers={
            **auth_headers(app, user or app.state.dataset.reviewer),
            "Idempotency-Key": key,
        },
    )


async def count_rows(app: Any, model: Any) -> int:
    async with app.state.session_factory() as session:
        return int(await session.scalar(sa.select(sa.func.count()).select_from(model)) or 0)


# --- Validasi murni -----------------------------------------------------------


def test_payload_authorize_diterima() -> None:
    from app.db.models import ApprovalDecision
    from app.services.gate2 import _validate_gate2_decision

    result = _validate_gate2_decision("authorize")
    assert result == ApprovalDecision.AUTHORIZE


def test_payload_reject_diterima() -> None:
    from app.db.models import ApprovalDecision
    from app.services.gate2 import _validate_gate2_decision

    result = _validate_gate2_decision("reject")
    assert result == ApprovalDecision.REJECT


def test_payload_invalid_ditolak() -> None:
    from app.api.errors import ApiError
    from app.services.gate2 import _validate_gate2_decision

    with pytest.raises(ApiError) as error:
        _validate_gate2_decision("invalid")
    assert error.value.status_code == 400
    assert error.value.code == "VALIDATION_ERROR"


def test_sidik_jari_bergantung_isi_dan_cakupan() -> None:
    first = request_fingerprint("gate2:abc", {"decision": "authorize"})
    second = request_fingerprint("gate2:abc", {"decision": "authorize"})
    third = request_fingerprint("gate2:abc", {"decision": "reject"})
    fourth = request_fingerprint("gate2:def", {"decision": "authorize"})

    assert first == second
    assert first != third
    assert first != fourth


# --- Service pending_gate2 ----------------------------------------------------


@pytest.mark.asyncio
async def test_pending_gate2_kembalikan_none_belum_otorisasi(app: Any) -> None:
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.AWAITING_GATE2
        await session.commit()
        result = await pending_gate2(session, run)
    assert result is None


@pytest.mark.asyncio
async def test_pending_gate2_kembalikan_otorisasi_sudah_ada(app: Any) -> None:
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.AWAITING_GATE2
        session.add(
            Approval(
                project_id=run.project_id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        result = await pending_gate2(session, run)
    assert result is not None
    assert result["authorized"] is True
    assert result["required_role"] == "peninjau"


# --- Endpoint -----------------------------------------------------------------


@pytest.mark.parametrize("decision", ["authorize", "reject"])
@pytest.mark.asyncio
async def test_gate2_tanpa_pengesahan_ditolak(
    app: Any,
    client: AsyncClient,
    decision: str,
) -> None:
    ids = await prepare_gate2(app, with_endorsement=False)

    response = await post_gate2(
        client,
        app,
        ids["run_id"],
        decision,
        note="Alasan penolakan" if decision == "reject" else None,
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ENDORSEMENT_REQUIRED"
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        gate2_count = int(
            await session.scalar(
                sa.select(sa.func.count())
                .select_from(Approval)
                .where(Approval.run_id == ids["run_id"], Approval.gate == 2)
            )
            or 0
        )
    assert run.status == RunStatus.AWAITING_GATE2
    assert gate2_count == 0


@pytest.mark.asyncio
async def test_reject_tanpa_alasan_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    response = await post_gate2(client, app, ids["run_id"], "reject", note="   ")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "REJECTION_REASON_REQUIRED"
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        gate2_count = int(
            await session.scalar(
                sa.select(sa.func.count())
                .select_from(Approval)
                .where(Approval.run_id == ids["run_id"], Approval.gate == 2)
            )
            or 0
        )
    assert run.status == RunStatus.AWAITING_GATE2
    assert gate2_count == 0


@pytest.mark.asyncio
async def test_peninjau_boleh_authorize(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    response = await post_gate2(client, app, ids["run_id"], "authorize")

    assert response.status_code == 202
    # Pengiriman berjalan sebagai langkah agen di proses ini, jadi run selesai
    # dalam permintaan yang sama.
    assert response.json() == {"run_id": str(ids["run_id"]), "status": "completed"}
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        gate2 = await session.scalar(
            sa.select(Approval).where(Approval.run_id == ids["run_id"], Approval.gate == 2)
        )
        audit = list(
            await session.scalars(sa.select(AuditLog).where(AuditLog.run_id == ids["run_id"]))
        )
        artifact = await session.scalar(
            sa.select(Artifact).where(
                Artifact.run_id == ids["run_id"],
                Artifact.kind == ArtifactKind.PACKAGE_ZIP,
            )
        )
        report_artifact = await session.scalar(
            sa.select(Artifact).where(
                Artifact.run_id == ids["run_id"],
                Artifact.kind == ArtifactKind.REPORT_PDF,
            )
        )
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == ids["run_id"]).order_by(RunEvent.seq)
            )
        )
    assert run.status == RunStatus.COMPLETED
    assert run.finished_at is not None
    assert gate2 is not None
    assert gate2.decision == ApprovalDecision.AUTHORIZE
    assert gate2.target_type == ApprovalTarget.PACKAGE
    actions = [item.action for item in audit]
    assert set(actions) == {
        "revision.written",
        "gate2.authorized",
        "run.completed",
        "artifact.report_generated",
        "package.sent",
    }
    assert len(actions) == len(set(actions))
    assert artifact is not None
    assert artifact.kind == ArtifactKind.PACKAGE_ZIP
    assert len(artifact.sha256) == 64
    assert report_artifact is not None
    assert report_artifact.kind == ArtifactKind.REPORT_PDF
    assert len(report_artifact.sha256) == 64
    tool_events = [event for event in events if event.tool_name == "send_package"]
    assert [event.type.value for event in tool_events] == ["tool_call", "tool_result"]
    assert tool_events[-1].payload["artifact_kind"] == "package_zip"


@pytest.mark.asyncio
async def test_peninjau_boleh_reject(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    response = await post_gate2(client, app, ids["run_id"], "reject", note="Belum siap")

    assert response.status_code == 202
    assert response.json() == {"run_id": str(ids["run_id"]), "status": "rejected"}
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        gate2 = await session.scalar(
            sa.select(Approval).where(Approval.run_id == ids["run_id"], Approval.gate == 2)
        )
        audit = list(
            await session.scalars(sa.select(AuditLog).where(AuditLog.run_id == ids["run_id"]))
        )
        revision = await session.scalar(sa.select(Revision).where(Revision.run_id == ids["run_id"]))
    assert run.status == RunStatus.REJECTED
    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
    assert project.status == ProjectStatus.NEEDS_REVISION
    assert gate2.decision == ApprovalDecision.REJECT
    assert gate2.note == "Belum siap"
    assert revision.status == RevisionStatus.REJECTED
    assert [item.action for item in audit] == ["revision.written", "gate2.rejected"]
    assert audit[-1].metadata_ == {
        "decision": "reject",
        "note_length": len("Belum siap"),
    }


@pytest.mark.asyncio
async def test_pengusul_tidak_boleh_memutuskan_gate2(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    response = await post_gate2(
        client, app, ids["run_id"], "authorize", user=app.state.dataset.owner
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_orang_lain_tidak_boleh_memutuskan(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    response = await post_gate2(
        client, app, ids["run_id"], "authorize", user=app.state.dataset.outsider
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_tanpa_reviewer_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)
    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        project.reviewer_id = None
        await session.commit()

    response = await post_gate2(client, app, ids["run_id"], "authorize")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "REVIEWER_UNASSIGNED"


@pytest.mark.asyncio
async def test_tanpa_kunci_idempotensi_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    response = await client.post(
        f"/api/v1/runs/{ids['run_id']}/gate2",
        json={"decision": "authorize"},
        headers=auth_headers(app, app.state.dataset.reviewer),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_kunci_sama_isi_sama_memutar_ulang_respons(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    first = await post_gate2(client, app, ids["run_id"], "authorize")
    second = await post_gate2(client, app, ids["run_id"], "authorize")

    assert first.status_code == 202
    assert second.status_code == 202
    assert first.json() == second.json()
    async with app.state.session_factory() as session:
        gate2_count = int(
            await session.scalar(
                sa.select(sa.func.count())
                .select_from(Approval)
                .where(Approval.run_id == ids["run_id"], Approval.gate == 2)
            )
            or 0
        )
        audits = int(
            await session.scalar(
                sa.select(sa.func.count())
                .select_from(AuditLog)
                .where(AuditLog.action == "gate2.authorized")
            )
            or 0
        )
    assert gate2_count == 1  # Hanya satu baris gate2
    assert audits == 1


@pytest.mark.asyncio
async def test_kunci_sama_isi_berbeda_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    await post_gate2(client, app, ids["run_id"], "authorize", key="kunci-pertama-001")
    response = await post_gate2(client, app, ids["run_id"], "reject", key="kunci-kedua-0002")

    assert response.status_code == 409
    # Kunci berbeda tapi run sudah diputuskan -> ALREADY_DECIDED
    assert response.json()["error"]["code"] == "ALREADY_DECIDED"


@pytest.mark.asyncio
async def test_keputusan_berbeda_setelah_diputuskan_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    await post_gate2(client, app, ids["run_id"], "authorize", key="kunci-pertama-001")
    response = await post_gate2(client, app, ids["run_id"], "reject", key="kunci-kedua-0002")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ALREADY_DECIDED"


@pytest.mark.asyncio
async def test_gerbang_tidak_menunggu_ditolak(app: Any, client: AsyncClient) -> None:
    await prepare_gate2(app)
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.COMPLETED
        await session.commit()
        terminal_id = run.id

    response = await post_gate2(client, app, terminal_id, "authorize")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "GATE_NOT_PENDING"


@pytest.mark.asyncio
async def test_reject_setelah_authorize_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    await post_gate2(client, app, ids["run_id"], "authorize", key="kunci-pertama-001")
    response = await post_gate2(client, app, ids["run_id"], "reject", key="kunci-kedua-0002")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ALREADY_DECIDED"


# --- Resume graf ---------------------------------------------------------------


class _BrokenGraph:
    """Graf palsu yang selalu gagal dilanjutkan."""

    async def aget_state(self, _config: dict[str, Any]) -> Any:
        raise RuntimeError("graf mati")


@pytest.mark.asyncio
async def test_resume_gagal_mempertahankan_status_menunggu(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)
    app.state.agent_graph = _BrokenGraph()

    response = await post_gate2(client, app, ids["run_id"], "authorize")

    assert response.status_code == 202
    assert response.json() == {"run_id": str(ids["run_id"]), "status": "awaiting_gate2"}
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        failures = list(
            await session.scalars(
                sa.select(RunEvent).where(
                    RunEvent.run_id == ids["run_id"], RunEvent.type == "error"
                )
            )
        )
    assert run.status == RunStatus.AWAITING_GATE2
    assert failures and failures[-1].payload["code"] == "GATE_RESUME_FAILED"


@pytest.mark.asyncio
async def test_kunci_tersimpan_tidak_bocor_ke_pengguna_lain(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    first = await post_gate2(client, app, ids["run_id"], "authorize")
    other = await post_gate2(
        client, app, ids["run_id"], "authorize", user=app.state.dataset.outsider
    )

    assert first.status_code == 202
    assert other.status_code == 403
    assert other.json()["error"]["code"] == "FORBIDDEN"


# --- Package build (murni) ------------------------------------------------------


@pytest.mark.asyncio
async def test_build_package_menghasilkan_path_dan_hash(app: Any) -> None:
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        project = await session.get(Project, run.project_id)
        revision = Revision(
            id=uuid.uuid4(),
            project_id=project.id,
            run_id=run.id,
            base_document_id=app.state.dataset.draft_doc.id,
            output_document_id=app.state.dataset.draft_doc.id,
            status=RevisionStatus.DRAFT,
            diff=[
                {
                    "finding_id": "dummy",
                    "element": "margin_kiri",
                    "before": "2,54 cm",
                    "after": "3,00 cm",
                }
            ],
        )
        session.add(revision)
        await session.commit()
        rev_id = revision.id

    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        project = await session.get(Project, run.project_id)
        revision = await session.get(Revision, rev_id)
        path, sha256 = await build_package(session, run, project, revision, revision.diff or [])

    assert path.endswith(".zip")
    assert len(sha256) == 64


# --- Penerima simbolis dan pengiriman ulang -----------------------------------


def test_penanda_penerima_test_dipetakan_ke_allowlist(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMAIL_TEST_RECIPIENTS", "kotak-uji@telisik.example,lain@telisik.example")
    address, allowed = _resolve_recipient("test")
    assert allowed is True
    assert address == "kotak-uji@telisik.example"


def test_penerima_di_luar_allowlist_ditolak(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMAIL_TEST_RECIPIENTS", "kotak-uji@telisik.example")
    address, allowed = _resolve_recipient("hacker@evil.com")
    assert allowed is False
    assert address is None


async def post_send(
    client: AsyncClient,
    app: Any,
    run_id: uuid.UUID,
    *,
    key: str = "kunci-kirim-ulang-0001",
    user: Any = None,
) -> Any:
    return await client.post(
        f"/api/v1/runs/{run_id}/send",
        headers={
            **auth_headers(app, user or app.state.dataset.owner),
            "Idempotency-Key": key,
        },
    )


@pytest.mark.asyncio
async def test_send_tanpa_otorisasi_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)

    response = await post_send(client, app, ids["run_id"])

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "APPROVAL_REQUIRED"


@pytest.mark.asyncio
async def test_send_setelah_selesai_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)
    await post_gate2(client, app, ids["run_id"], "authorize")

    response = await post_send(client, app, ids["run_id"])

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "GATE_NOT_PENDING"


@pytest.mark.asyncio
async def test_send_mengirim_ulang_setelah_gagal(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        run.status = RunStatus.FAILED
        session.add(
            Approval(
                project_id=run.project_id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="Ulangi kirim",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()

    response = await post_send(client, app, ids["run_id"])

    assert response.status_code == 202
    assert response.json() == {"run_id": str(ids["run_id"]), "status": "completed"}
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        artifact = await session.scalar(sa.select(Artifact).where(Artifact.run_id == ids["run_id"]))
    assert run.status == RunStatus.COMPLETED
    assert artifact is not None


@pytest.mark.asyncio
async def test_authorize_tanpa_revisi_membuat_run_gagal(app: Any, client: AsyncClient) -> None:
    ids = await prepare_gate2(app)
    async with app.state.session_factory() as session:
        revision = await session.scalar(sa.select(Revision).where(Revision.run_id == ids["run_id"]))
        await session.delete(revision)
        artifacts = list(
            await session.scalars(sa.select(Artifact).where(Artifact.run_id == ids["run_id"]))
        )
        for artifact in artifacts:
            await session.delete(artifact)
        await session.commit()

    response = await post_gate2(client, app, ids["run_id"], "authorize")

    assert response.status_code == 202
    assert response.json()["status"] == "failed"
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        errors = list(
            await session.scalars(
                sa.select(RunEvent).where(
                    RunEvent.run_id == ids["run_id"], RunEvent.type == "error"
                )
            )
        )
        artifact_count = int(
            await session.scalar(
                sa.select(sa.func.count())
                .select_from(Artifact)
                .where(Artifact.run_id == ids["run_id"])
            )
            or 0
        )
    assert run.status == RunStatus.FAILED
    assert run.error_code == "REVISION_NOT_FOUND"
    assert errors and errors[-1].payload["code"] == "REVISION_NOT_FOUND"
    assert artifact_count == 0
