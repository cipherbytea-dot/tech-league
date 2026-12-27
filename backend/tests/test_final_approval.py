"""Uji Persetujuan Final: keputusan otomatis, jalur warisan, idempotensi, kirim.

Deterministik, tanpa jaringan, tanpa model AI. Seluruh data sintetis.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import auth_headers
from httpx import AsyncClient

from app.agent.graph import (
    ApprovalRequiredError,
    build_agent_graph,
    graph_config,
)
from app.db.models import (
    Approval,
    ApprovalDecision,
    ApprovalTarget,
    Artifact,
    ArtifactKind,
    AuditLog,
    Finding,
    FindingStatus,
    Project,
    ProjectStatus,
    Revision,
    Run,
    RunEvent,
    RunStatus,
    Severity,
)
from app.services.final_approval import auto_resolve_final_approval
from app.services.idempotency import (
    normalize_key,
    request_fingerprint,
)
from app.services.revision_payload import InvalidEditPayload, validate_edit_payload

MARGIN_PROPOSAL = {"action": "set_margin", "params": {"side": "left", "cm": 3.0}}
KEY = "kunci-persetujuan-final-0001"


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


async def prepare_final_approval(app: Any) -> dict[str, Any]:
    """Ubah run uji menjadi ``awaiting_approval`` dengan dua temuan ``open``."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.AWAITING_APPROVAL
        run.plan = [
            {"step": 1, "action": "check_compliance", "label": "Periksa", "status": "done"},
            {
                "step": 2,
                "action": "final_approval",
                "label": "Persetujuan Final",
                "status": "running",
            },
        ]
        margin = _finding(run.id, "MARGIN_KIRI", Severity.PENGGUGUR, MARGIN_PROPOSAL)
        manual = _finding(run.id, "SITASI_GAYA", Severity.CATATAN, None)
        session.add_all([margin, manual])
        await session.commit()
        return {"run_id": run.id, "margin": margin.id, "manual": manual.id}


def decisions_for(ids: dict[str, Any], *, margin: str = "accept") -> list[dict[str, Any]]:
    """Keputusan lengkap untuk dua temuan uji."""
    margin_decision: dict[str, Any] = {"finding_id": str(ids["margin"]), "decision": margin}
    if margin == "edit":
        margin_decision["edited_payload"] = {
            "action": "set_margin",
            "params": {"side": "left", "cm": 3.5},
        }
    return [margin_decision, {"finding_id": str(ids["manual"]), "decision": "reject"}]


async def post_final_approval(
    client: AsyncClient,
    app: Any,
    run_id: uuid.UUID,
    decisions: list[dict[str, Any]],
    *,
    key: str = KEY,
    user: Any = None,
) -> Any:
    return await client.post(
        f"/api/v1/runs/{run_id}/final-approval",
        json={"decisions": decisions},
        headers={
            **auth_headers(app, user or app.state.dataset.owner),
            "Idempotency-Key": key,
        },
    )


async def count_rows(app: Any, model: Any) -> int:
    async with app.state.session_factory() as session:
        return int(await session.scalar(sa.select(sa.func.count()).select_from(model)) or 0)


# --- Validasi payload revisi (murni) -----------------------------------------


def test_payload_edit_margin_dinormalkan() -> None:
    payload = validate_edit_payload(
        {"action": "set_margin", "params": {"side": "left", "cm": 3, "lain": "abaikan"}}
    )

    assert payload == {"action": "set_margin", "params": {"side": "left", "cm": 3.0}}


def test_payload_edit_aksi_tidak_diizinkan_ditolak() -> None:
    with pytest.raises(InvalidEditPayload):
        validate_edit_payload({"action": "hapus_halaman", "params": {}})


def test_payload_edit_di_luar_batas_ditolak() -> None:
    with pytest.raises(InvalidEditPayload):
        validate_edit_payload({"action": "set_font_size", "params": {"pt": 72}})


def test_payload_edit_sisi_margin_tidak_dikenal_ditolak() -> None:
    with pytest.raises(InvalidEditPayload):
        validate_edit_payload({"action": "set_margin", "params": {"side": "tengah", "cm": 3.0}})


# --- Idempotensi (murni) ------------------------------------------------------


def test_kunci_idempotensi_pendek_ditolak() -> None:
    from app.api.errors import ApiError

    with pytest.raises(ApiError) as error:
        normalize_key("pendek")

    assert error.value.status_code == 400
    assert error.value.code == "VALIDATION_ERROR"


def test_sidik_jari_bergantung_isi_dan_cakupan() -> None:
    first = request_fingerprint("final-approval:abc", {"decisions": []})
    second = request_fingerprint("final-approval:abc", {"decisions": []})
    third = request_fingerprint("final-approval:abc", {"decisions": [{"decision": "accept"}]})
    fourth = request_fingerprint("final-approval:def", {"decisions": []})

    assert first == second
    assert first != third
    assert first != fourth


# --- Keputusan otomatis --------------------------------------------------------


@pytest.mark.asyncio
async def test_graf_memutuskan_temuan_otomatis_lalu_paket_terkirim(app: Any) -> None:
    ids = await prepare_final_approval(app)
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        settings=app.state.settings,
    )

    result = await graph.ainvoke({"run_id": str(ids["run_id"])}, graph_config(ids["run_id"]))

    assert "__interrupt__" not in result
    assert await count_rows(app, Approval) == 2
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        project = await session.get(Project, app.state.dataset.project.id)
        findings = list(
            await session.scalars(sa.select(Finding).where(Finding.run_id == ids["run_id"]))
        )
        approvals = list(
            await session.scalars(sa.select(Approval).where(Approval.run_id == ids["run_id"]))
        )
        audit = list(
            await session.scalars(sa.select(AuditLog).where(AuditLog.run_id == ids["run_id"]))
        )
        revision = await session.scalar(sa.select(Revision).where(Revision.run_id == ids["run_id"]))
        package = await session.scalar(
            sa.select(Artifact).where(
                Artifact.run_id == ids["run_id"],
                Artifact.kind == ArtifactKind.PACKAGE_ZIP,
            )
        )
    assert run is not None and run.status == RunStatus.COMPLETED
    assert run.finished_at is not None
    assert project is not None and project.status == ProjectStatus.SUBMITTED
    assert all(item.status == FindingStatus.ACCEPTED for item in findings)
    assert len(approvals) == 2
    assert {item.decision for item in approvals} == {ApprovalDecision.ACCEPT}
    assert all(item.actor_id == app.state.dataset.owner.id for item in approvals)
    assert all(item.note == "Diputuskan otomatis oleh sistem." for item in approvals)
    decided = next(item for item in audit if item.action == "final_approval.decided")
    assert decided.metadata_.get("auto") is True
    assert decided.metadata_.get("accepted") == 2
    assert revision is not None
    assert package is not None
    snapshot = await graph.aget_state(graph_config(ids["run_id"]))
    assert not tuple(snapshot.next)


@pytest.mark.asyncio
async def test_graf_menolak_revisi_tanpa_persetujuan(
    app: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ids = await prepare_final_approval(app)
    async with app.state.session_factory() as session:
        finding = await session.get(Finding, ids["margin"])
        finding.status = FindingStatus.ACCEPTED
        await session.commit()

    async def tanpa_keputusan(*_args: Any, **_kwargs: Any) -> None:
        return None

    monkeypatch.setattr("app.agent.graph.auto_resolve_final_approval", tanpa_keputusan)
    graph = build_agent_graph(
        app.state.session_factory, storage_root=app.state.settings.storage_root or None
    )

    with pytest.raises(ApprovalRequiredError):
        await graph.ainvoke({"run_id": str(ids["run_id"])}, graph_config(ids["run_id"]))


# --- Endpoint ------------------------------------------------------------------


@pytest.mark.asyncio
async def test_pratinjau_persetujuan_final_memuat_temuan_open(
    app: Any, client: AsyncClient
) -> None:
    ids = await prepare_final_approval(app)

    response = await client.get(
        f"/api/v1/runs/{ids['run_id']}/approvals",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["pending_approval"] is True
    assert len(body["findings"]) == 2
    assert body["findings"][0]["severity"] == "penggugur"
    assert body["revisions_preview"][0]["element"] == "margin_kiri"
    assert body["revisions_preview"][0]["after"] == "3,00 cm"
    assert body["revisions_preview"][0]["before"] == "2,54 cm"
    assert "pending_gate" not in body


@pytest.mark.asyncio
async def test_keputusan_tidak_lengkap_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)

    response = await post_final_approval(
        client,
        app,
        ids["run_id"],
        [{"finding_id": str(ids["margin"]), "decision": "accept"}],
    )

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "INCOMPLETE_APPROVAL"
    assert error["details"]["missing_finding_ids"] == [str(ids["manual"])]
    assert await count_rows(app, Approval) == 0


@pytest.mark.asyncio
async def test_tanpa_kunci_idempotensi_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)

    response = await client.post(
        f"/api/v1/runs/{ids['run_id']}/final-approval",
        json={"decisions": decisions_for(ids)},
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_pengguna_lain_tidak_boleh_memutuskan(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)

    response = await post_final_approval(
        client,
        app,
        ids["run_id"],
        decisions_for(ids),
        user=app.state.dataset.outsider,
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_langkah_kesepuluh_final_approval_baru_selesai_setelah_keputusan(
    app: Any, client: AsyncClient
) -> None:
    ids = await prepare_final_approval(app)
    plan = [
        {
            "step": 9,
            "action": "find_replacement",
            "label": "Cari pengganti",
            "status": "done",
        },
        {
            "step": 10,
            "action": "final_approval",
            "label": "Persetujuan Final",
            "status": "running",
        },
    ]
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        run.plan = plan
        await session.commit()

    before = await client.get(
        f"/api/v1/runs/{ids['run_id']}",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert before.status_code == 200
    assert before.json()["plan"][1]["status"] == "running"

    response = await post_final_approval(client, app, ids["run_id"], decisions_for(ids))

    assert response.status_code == 202
    after = await client.get(
        f"/api/v1/runs/{ids['run_id']}",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert after.status_code == 200
    final_step = after.json()["plan"][1]
    assert final_step == {
        "step": 10,
        "action": "final_approval",
        "label": "Persetujuan Final",
        "status": "done",
    }


@pytest.mark.asyncio
async def test_accept_dan_reject_tersimpan_lalu_agen_menulis_dan_mengirim(
    app: Any, client: AsyncClient
) -> None:
    ids = await prepare_final_approval(app)

    response = await post_final_approval(client, app, ids["run_id"], decisions_for(ids))

    assert response.status_code == 202
    assert response.json() == {"run_id": str(ids["run_id"]), "status": "completed"}
    async with app.state.session_factory() as session:
        margin = await session.get(Finding, ids["margin"])
        manual = await session.get(Finding, ids["manual"])
        run = await session.get(Run, ids["run_id"])
        project = await session.get(Project, app.state.dataset.project.id)
        approvals = list(
            await session.scalars(sa.select(Approval).where(Approval.run_id == ids["run_id"]))
        )
        audit = list(
            await session.scalars(sa.select(AuditLog).where(AuditLog.run_id == ids["run_id"]))
        )
        revision = await session.scalar(sa.select(Revision).where(Revision.run_id == ids["run_id"]))
        package = await session.scalar(
            sa.select(Artifact).where(
                Artifact.run_id == ids["run_id"],
                Artifact.kind == ArtifactKind.PACKAGE_ZIP,
            )
        )
    assert margin.status == FindingStatus.ACCEPTED
    assert manual.status == FindingStatus.REJECTED
    assert run.status == RunStatus.COMPLETED
    assert project.status == ProjectStatus.SUBMITTED
    assert run.plan[1] == {
        "step": 2,
        "action": "final_approval",
        "label": "Persetujuan Final",
        "status": "done",
    }
    async with app.state.session_factory() as session:
        plan_events = list(
            await session.scalars(
                sa.select(RunEvent)
                .where(RunEvent.run_id == ids["run_id"], RunEvent.type == "plan")
                .order_by(RunEvent.seq)
            )
        )
    assert any(
        event.payload.get("plan") == run.plan and event.payload["plan"][1]["status"] == "done"
        for event in plan_events
    )
    assert len(approvals) == 2
    assert {item.decision for item in approvals} == {
        ApprovalDecision.ACCEPT,
        ApprovalDecision.REJECT,
    }
    assert all(item.target_type == ApprovalTarget.FINDING for item in approvals)
    actions = {item.action for item in audit}
    assert {
        "final_approval.decided",
        "revision.written",
        "package.sent",
        "run.completed",
    } <= actions
    assert revision is not None and package is not None


@pytest.mark.asyncio
async def test_edit_menyimpan_payload_tervalidasi(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)

    response = await post_final_approval(
        client,
        app,
        ids["run_id"],
        decisions_for(ids, margin="edit"),
    )

    assert response.status_code == 202
    async with app.state.session_factory() as session:
        approval = await session.scalar(
            sa.select(Approval).where(Approval.target_id == ids["margin"])
        )
        finding = await session.get(Finding, ids["margin"])
    assert finding.status == FindingStatus.EDITED
    assert approval.decision == ApprovalDecision.EDIT
    assert approval.edited_payload == {
        "action": "set_margin",
        "params": {"side": "left", "cm": 3.5},
    }


@pytest.mark.asyncio
async def test_edit_tanpa_payload_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)

    response = await post_final_approval(
        client,
        app,
        ids["run_id"],
        [
            {"finding_id": str(ids["margin"]), "decision": "edit"},
            {"finding_id": str(ids["manual"]), "decision": "reject"},
        ],
    )

    assert response.status_code == 400
    assert await count_rows(app, Approval) == 0


@pytest.mark.asyncio
async def test_edit_di_luar_skema_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)

    response = await post_final_approval(
        client,
        app,
        ids["run_id"],
        [
            {
                "finding_id": str(ids["margin"]),
                "decision": "edit",
                "edited_payload": {"action": "set_margin", "params": {"side": "left", "cm": 99}},
            },
            {"finding_id": str(ids["manual"]), "decision": "reject"},
        ],
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "POLICY_VIOLATION"
    assert await count_rows(app, Approval) == 0


@pytest.mark.asyncio
async def test_semua_reject_membuat_revisi_tetap_dan_paket_terkirim(
    app: Any, client: AsyncClient
) -> None:
    ids = await prepare_final_approval(app)

    response = await post_final_approval(
        client,
        app,
        ids["run_id"],
        [
            {"finding_id": str(ids["margin"]), "decision": "reject"},
            {"finding_id": str(ids["manual"]), "decision": "reject"},
        ],
    )

    assert response.status_code == 202
    assert response.json() == {"run_id": str(ids["run_id"]), "status": "completed"}
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        project = await session.get(Project, app.state.dataset.project.id)
        revision = await session.scalar(sa.select(Revision).where(Revision.run_id == ids["run_id"]))
        package = await session.scalar(
            sa.select(Artifact).where(
                Artifact.run_id == ids["run_id"],
                Artifact.kind == ArtifactKind.PACKAGE_ZIP,
            )
        )
    assert run.status == RunStatus.COMPLETED
    assert project.status == ProjectStatus.SUBMITTED
    assert revision is not None and revision.diff == []
    assert package is not None


@pytest.mark.asyncio
async def test_kunci_sama_isi_sama_memutar_ulang_respons(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)
    decisions = decisions_for(ids)

    first = await post_final_approval(client, app, ids["run_id"], decisions)
    second = await post_final_approval(client, app, ids["run_id"], decisions)

    assert first.status_code == 202
    assert second.status_code == 202
    assert first.json() == {"run_id": str(ids["run_id"]), "status": "completed"}
    assert second.json() == {
        "run_id": str(ids["run_id"]),
        "status": "completed",
        "replayed": True,
    }
    assert await count_rows(app, Approval) == 2
    async with app.state.session_factory() as session:
        audits = int(
            await session.scalar(
                sa.select(sa.func.count())
                .select_from(AuditLog)
                .where(AuditLog.action == "final_approval.decided")
            )
            or 0
        )
    assert audits == 1


@pytest.mark.asyncio
async def test_kunci_sama_isi_berbeda_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)

    await post_final_approval(client, app, ids["run_id"], decisions_for(ids))
    response = await post_final_approval(
        client, app, ids["run_id"], decisions_for(ids, margin="edit")
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


@pytest.mark.asyncio
async def test_keputusan_berbeda_setelah_diputuskan_ditolak(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)

    await post_final_approval(
        client, app, ids["run_id"], decisions_for(ids), key="kunci-pertama-001"
    )
    response = await post_final_approval(
        client, app, ids["run_id"], decisions_for(ids, margin="edit"), key="kunci-kedua-0002"
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ALREADY_DECIDED"


@pytest.mark.asyncio
async def test_persetujuan_tidak_menunggu_ditolak(app: Any, client: AsyncClient) -> None:
    await prepare_final_approval(app)
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.COMPLETED
        await session.commit()
        terminal_id = run.id

    response = await post_final_approval(
        client,
        app,
        terminal_id,
        [{"finding_id": str(uuid.uuid4()), "decision": "reject"}],
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "APPROVAL_NOT_PENDING"


@pytest.mark.asyncio
async def test_tanpa_temuan_persetujuan_dilewati_dengan_audit(
    app: Any, client: AsyncClient
) -> None:
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.AWAITING_APPROVAL
        run.plan = [
            {
                "step": 1,
                "action": "final_approval",
                "label": "Persetujuan Final",
                "status": "running",
            }
        ]
        await session.commit()
        run_id = run.id

    response = await post_final_approval(client, app, run_id, [])

    assert response.status_code == 202
    assert response.json() == {"run_id": str(run_id), "status": "completed"}
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        audit = list(await session.scalars(sa.select(AuditLog).where(AuditLog.run_id == run_id)))
        revision = await session.scalar(sa.select(Revision).where(Revision.run_id == run_id))
        package = await session.scalar(
            sa.select(Artifact).where(
                Artifact.run_id == run_id,
                Artifact.kind == ArtifactKind.PACKAGE_ZIP,
            )
        )
    assert run.status == RunStatus.COMPLETED
    assert "final_approval_skipped_no_findings" in {item.action for item in audit}
    assert await count_rows(app, Approval) == 0
    assert revision is not None and revision.diff == []
    assert package is not None


class _BrokenGraph:
    """Graf palsu yang selalu gagal dilanjutkan."""

    async def aget_state(self, _config: dict[str, Any]) -> Any:
        raise RuntimeError("graf mati")


@pytest.mark.asyncio
async def test_resume_gagal_mempertahankan_status_menunggu(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)
    app.state.agent_graph = _BrokenGraph()

    response = await post_final_approval(client, app, ids["run_id"], decisions_for(ids))

    assert response.status_code == 202
    assert response.json() == {"run_id": str(ids["run_id"]), "status": "awaiting_approval"}
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        failures = list(
            await session.scalars(
                sa.select(RunEvent).where(
                    RunEvent.run_id == ids["run_id"], RunEvent.type == "error"
                )
            )
        )
    assert run.status == RunStatus.AWAITING_APPROVAL
    assert await count_rows(app, Approval) == 2
    assert failures and failures[-1].payload["code"] == "APPROVAL_RESUME_FAILED"


@pytest.mark.asyncio
async def test_kunci_tersimpan_tidak_bocor_ke_pengguna_lain(app: Any, client: AsyncClient) -> None:
    ids = await prepare_final_approval(app)
    decisions = decisions_for(ids)

    first = await post_final_approval(client, app, ids["run_id"], decisions)
    other = await post_final_approval(
        client,
        app,
        ids["run_id"],
        decisions,
        user=app.state.dataset.outsider,
    )

    assert first.status_code == 202
    assert other.status_code == 403
    assert other.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_kunci_kedaluwarsa_boleh_dipakai_lagi(app: Any) -> None:
    from app.db.models import IdempotencyKey
    from app.services.idempotency import recall, remember

    old = datetime.now(UTC) - timedelta(hours=25)
    async with app.state.session_factory() as session:
        session.add(
            IdempotencyKey(
                key="kunci-kedaluwarsa-01",
                scope="final-approval:lama",
                request_hash="hash-lama",
                response_status=202,
                response_body={"run_id": "lama", "status": "running"},
                created_at=old,
            )
        )
        await session.commit()

        assert (
            await recall(session, "kunci-kedaluwarsa-01", "final-approval:lama", "hash-lama")
            is None
        )
        remember(
            session,
            "kunci-kedaluwarsa-01",
            "final-approval:baru",
            "hash-baru",
            202,
            {"run_id": "baru", "status": "running"},
        )
        await session.commit()
        replay = await recall(session, "kunci-kedaluwarsa-01", "final-approval:baru", "hash-baru")

    assert replay == {"status": 202, "body": {"run_id": "baru", "status": "running"}}


@pytest.mark.asyncio
async def test_kiriman_ulang_keputusan_tidak_mengirim_paket_ganda(
    app: Any, client: AsyncClient
) -> None:
    ids = await prepare_final_approval(app)
    decisions = decisions_for(ids)

    first = await post_final_approval(
        client, app, ids["run_id"], decisions, key="kunci-pertama-001"
    )
    second = await post_final_approval(
        client, app, ids["run_id"], decisions, key="kunci-kedua-0002"
    )

    assert first.status_code == 202
    assert second.status_code == 202
    assert first.json()["status"] == "completed"
    assert second.json()["status"] == "completed"
    async with app.state.session_factory() as session:
        packages = int(
            await session.scalar(
                sa.select(sa.func.count())
                .select_from(Artifact)
                .where(
                    Artifact.run_id == ids["run_id"],
                    Artifact.kind == ArtifactKind.PACKAGE_ZIP,
                )
            )
            or 0
        )
    assert packages == 1


@pytest.mark.asyncio
async def test_auto_resolve_melengkapi_temuan_warisan_dan_idempoten(app: Any) -> None:
    ids = await prepare_final_approval(app)
    async with app.state.session_factory() as session:
        margin = await session.get(Finding, ids["margin"])
        manual = await session.get(Finding, ids["manual"])
        margin.status = FindingStatus.EDITED
        manual.status = FindingStatus.REJECTED
        run = await session.get(Run, ids["run_id"])
        project = await session.get(Project, app.state.dataset.project.id)
        owner = await session.get(type(app.state.dataset.owner), app.state.dataset.owner.id)
        result = await auto_resolve_final_approval(session, run, project, owner)
        await session.commit()
        run_id = run.id
    assert len(result.events) == 2
    assert result.events[1]["type"] == "plan"
    assert result.events[1]["payload"]["plan"][-1]["status"] == "done"
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == run_id)))
        approvals = list(
            await session.scalars(sa.select(Approval).where(Approval.run_id == run_id))
        )
        audit = list(
            await session.scalars(
                sa.select(AuditLog).where(
                    AuditLog.run_id == run_id,
                    AuditLog.action == "final_approval.decided",
                )
            )
        )
        project = await session.get(Project, app.state.dataset.project.id)
        owner = await session.get(type(app.state.dataset.owner), app.state.dataset.owner.id)
        second = await auto_resolve_final_approval(session, run, project, owner)
        await session.commit()
    assert second.events == ()
    assert {item.status for item in findings} == {
        FindingStatus.ACCEPTED,
        FindingStatus.REJECTED,
    }
    assert len(approvals) == 2
    assert {item.decision for item in approvals} == {
        ApprovalDecision.ACCEPT,
        ApprovalDecision.REJECT,
    }
    assert len(audit) == 1
    assert audit[0].metadata_.get("auto") is True
    assert audit[0].metadata_.get("accepted") == 1
    assert audit[0].metadata_.get("rejected") == 1
    async with app.state.session_factory() as session:
        assert await session.scalar(sa.select(sa.func.count()).select_from(Approval)) == 2
