"""Uji pemantauan pascapengajuan (subfase 4.5).

Deterministik: tanpa jaringan, tanpa model AI, tanpa jeda nyata. Seluruh data
sintetis; klien Crossref memakai tape ``fixtures/``.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
import sqlalchemy as sa
from conftest import auth_headers, mock_client, tape_handler

from app.db.models import (
    AuditLog,
    MonitoringAlert,
    MonitoringAlertKind,
    MonitoringJob,
    Project,
    ProjectStatus,
    Reference,
    ReferenceStatus,
    Run,
    RunStatus,
)
from app.services.crossref import CrossrefClient
from app.services.monitoring import (
    acknowledge_alert,
    request_reverification,
    run_due_jobs,
    schedule_monitoring,
)

NOW = datetime(2026, 12, 15, 8, 30, 0, tzinfo=UTC)
RETRACTION_TAPE = "api/crossref/07_crossref_200_update_to_retraction.json"
FOUND_TAPE = "api/crossref/01_crossref_200.json"
REF_TITLE = "Pola Pengeluaran Rumah Tangga Pesisir"
REF_AUTHORS = "Rahmawati, S."
REF_JOURNAL = "Jurnal Fiktif Ekonomi"
REF_YEAR = 2020


async def _noop_sleep(_seconds: float) -> None:
    return None


def _client(tape: str) -> CrossrefClient:
    return CrossrefClient(
        mailto="contoh@telisik.test",
        client=mock_client(tape_handler(tape)),
        clock=lambda: NOW,
    )


def _error_client() -> CrossrefClient:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={})

    return CrossrefClient(
        mailto="contoh@telisik.test",
        client=mock_client(handler),
        retry_delays=(0.0, 0.0),
        sleep=_noop_sleep,
        jitter=False,
        clock=lambda: NOW,
    )


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _reference(
    project_id: uuid.UUID,
    *,
    doi: str | None = "10.1234/ref.01",
    status: ReferenceStatus = ReferenceStatus.VERIFIED,
) -> Reference:
    raw_text = f"Rahmawati, S. ({REF_YEAR}). {REF_TITLE}. {REF_JOURNAL}. https://doi.org/{doi}"
    return Reference(
        id=uuid.uuid4(),
        project_id=project_id,
        raw_text=raw_text,
        raw_hash=hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
        doi=doi,
        title=REF_TITLE,
        authors=REF_AUTHORS,
        year=REF_YEAR,
        journal=REF_JOURNAL,
        status=status,
        checked_at=NOW,
        created_at=NOW,
        updated_at=NOW,
    )


async def _seed_reference(
    app: Any,
    *,
    doi: str | None = "10.1234/ref.01",
    status: ReferenceStatus = ReferenceStatus.VERIFIED,
) -> Reference:
    async with app.state.session_factory() as session:
        reference = _reference(app.state.dataset.project.id, doi=doi, status=status)
        session.add(reference)
        await session.commit()
        return reference


async def _mark_submitted(app: Any) -> None:
    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        project.status = ProjectStatus.SUBMITTED
        # Endpoint run-now memakai waktu nyata; jaga retensi tetap di masa depan.
        project.retention_expires_at = max(NOW, datetime.now(UTC)) + timedelta(days=5)
        await session.commit()


async def _add_job(app: Any, reference_id: uuid.UUID, *, next_run_at: datetime = NOW) -> uuid.UUID:
    async with app.state.session_factory() as session:
        job = MonitoringJob(
            project_id=app.state.dataset.project.id,
            reference_id=reference_id,
            next_run_at=next_run_at,
            created_at=NOW,
        )
        session.add(job)
        await session.commit()
        return job.id


async def _count(app: Any, model: Any, *filters: Any) -> int:
    async with app.state.session_factory() as session:
        statement = sa.select(sa.func.count()).select_from(model)
        if filters:
            statement = statement.where(*filters)
        return int(await session.scalar(statement) or 0)


# --- Penjadwalan ----------------------------------------------------------------


@pytest.mark.asyncio
async def test_schedule_monitoring_hanya_referensi_verified(app: Any) -> None:
    verified = await _seed_reference(app)
    await _seed_reference(app, doi="10.1234/ref.02", status=ReferenceStatus.REVIEW)

    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        created = await schedule_monitoring(session, project=project, now=NOW)
        await session.commit()

    assert created == 1
    assert await _count(app, MonitoringJob, MonitoringJob.reference_id == verified.id) == 1


@pytest.mark.asyncio
async def test_schedule_monitoring_idempoten(app: Any) -> None:
    await _seed_reference(app)

    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        await schedule_monitoring(session, project=project, now=NOW)
        await schedule_monitoring(session, project=project, now=NOW)
        await session.commit()

    assert await _count(app, MonitoringJob) == 1


@pytest.mark.asyncio
async def test_request_reverification_membuat_job_jatuh_tempo(app: Any) -> None:
    reference = await _seed_reference(app, status=ReferenceStatus.REVIEW)

    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        row = await session.get(Reference, reference.id)
        job = await request_reverification(session, project=project, reference=row, now=NOW)
        await session.commit()
        assert job.next_run_at is not None

    assert await _count(app, MonitoringJob, MonitoringJob.reference_id == reference.id) == 1


# --- Putaran pemantauan ---------------------------------------------------------


@pytest.mark.asyncio
async def test_run_due_jobs_menandai_penarikan(app: Any) -> None:
    reference = await _seed_reference(app)
    await _add_job(app, reference.id)
    client = _client(RETRACTION_TAPE)

    result = await run_due_jobs(app.state.session_factory, client, now=NOW)

    assert result.checked == 1
    assert result.alerts_created == 1
    async with app.state.session_factory() as session:
        row = await session.get(Reference, reference.id)
        alert = await session.scalar(
            sa.select(MonitoringAlert).where(MonitoringAlert.reference_id == reference.id)
        )
        job = await session.scalar(
            sa.select(MonitoringJob).where(MonitoringJob.reference_id == reference.id)
        )
        audits = list(
            await session.scalars(
                sa.select(AuditLog).where(AuditLog.action == "monitoring.alert_created")
            )
        )
    assert row.status == ReferenceStatus.PROBLEM
    assert row.retraction_note and "ditarik" in row.retraction_note
    assert alert.kind == MonitoringAlertKind.RETRACTION
    assert alert.acknowledged_at is None
    assert job.last_status == ReferenceStatus.PROBLEM
    assert job.is_active is False
    assert len(audits) == 1


@pytest.mark.asyncio
async def test_run_due_jobs_tidak_menggandakan_alert(app: Any) -> None:
    reference = await _seed_reference(app)
    await _add_job(app, reference.id)
    client = _client(RETRACTION_TAPE)

    first = await run_due_jobs(app.state.session_factory, client, now=NOW)
    async with app.state.session_factory() as session:
        job = await session.scalar(
            sa.select(MonitoringJob).where(MonitoringJob.reference_id == reference.id)
        )
        job.is_active = True
        job.next_run_at = NOW
        await session.commit()
    second = await run_due_jobs(app.state.session_factory, client, now=NOW)

    assert first.alerts_created == 1
    assert second.alerts_created == 0
    assert await _count(app, MonitoringAlert) == 1


@pytest.mark.asyncio
async def test_run_due_jobs_referensi_tetap_verified(app: Any) -> None:
    reference = await _seed_reference(app)
    await _add_job(app, reference.id)
    client = _client(FOUND_TAPE)

    result = await run_due_jobs(app.state.session_factory, client, now=NOW)

    async with app.state.session_factory() as session:
        row = await session.get(Reference, reference.id)
        job = await session.scalar(
            sa.select(MonitoringJob).where(MonitoringJob.reference_id == reference.id)
        )
    assert result.alerts_created == 0
    assert row.status == ReferenceStatus.VERIFIED
    assert job.is_active is True
    assert job.last_status == ReferenceStatus.VERIFIED
    assert _as_utc(job.next_run_at) > NOW


@pytest.mark.asyncio
async def test_run_due_jobs_sumber_gagal_membuat_alert(app: Any) -> None:
    reference = await _seed_reference(app)
    await _add_job(app, reference.id)

    result = await run_due_jobs(app.state.session_factory, _error_client(), now=NOW)

    async with app.state.session_factory() as session:
        row = await session.get(Reference, reference.id)
        alert = await session.scalar(
            sa.select(MonitoringAlert).where(MonitoringAlert.reference_id == reference.id)
        )
        job = await session.scalar(
            sa.select(MonitoringJob).where(MonitoringJob.reference_id == reference.id)
        )
    assert result.alerts_created == 1
    assert row.status == ReferenceStatus.VERIFIED
    assert alert.kind == MonitoringAlertKind.SOURCE_UNAVAILABLE
    assert job.is_active is True
    assert _as_utc(job.next_run_at) > NOW


@pytest.mark.asyncio
async def test_run_due_jobs_tanpa_doi_menonaktifkan_job(app: Any) -> None:
    reference = await _seed_reference(app, doi=None)
    await _add_job(app, reference.id)

    result = await run_due_jobs(app.state.session_factory, _client(FOUND_TAPE), now=NOW)

    async with app.state.session_factory() as session:
        job = await session.scalar(
            sa.select(MonitoringJob).where(MonitoringJob.reference_id == reference.id)
        )
    assert result.checked == 1
    assert job.is_active is False


@pytest.mark.asyncio
async def test_run_due_jobs_di_luar_retensi_menonaktifkan_job(app: Any) -> None:
    reference = await _seed_reference(app)
    await _add_job(app, reference.id)
    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        project.retention_expires_at = NOW - timedelta(hours=1)
        await session.commit()

    result = await run_due_jobs(
        app.state.session_factory,
        _client(RETRACTION_TAPE),
        now=NOW,
    )

    async with app.state.session_factory() as session:
        job = await session.scalar(
            sa.select(MonitoringJob).where(MonitoringJob.reference_id == reference.id)
        )
    assert result.checked == 1
    assert result.alerts_created == 0
    assert job.is_active is False


@pytest.mark.asyncio
async def test_run_due_jobs_hanya_memproses_proyek_diminta(app: Any) -> None:
    reference = await _seed_reference(app)
    await _add_job(app, reference.id, next_run_at=NOW + timedelta(hours=5))

    # Tanpa project_id, job belum jatuh tempo sehingga dilewati.
    result = await run_due_jobs(app.state.session_factory, _client(FOUND_TAPE), now=NOW)
    assert result.checked == 0

    # Dengan project_id (run-now), job dijalankan meski belum jatuh tempo.
    forced = await run_due_jobs(
        app.state.session_factory,
        _client(FOUND_TAPE),
        project_id=app.state.dataset.project.id,
        now=NOW,
    )
    assert forced.checked == 1


# --- Pengakuan peringatan -------------------------------------------------------


@pytest.mark.asyncio
async def test_acknowledge_alert_mencatat_audit(app: Any) -> None:
    reference = await _seed_reference(app)
    async with app.state.session_factory() as session:
        alert = MonitoringAlert(
            project_id=app.state.dataset.project.id,
            reference_id=reference.id,
            kind=MonitoringAlertKind.RETRACTION,
            message="Artikel ditarik oleh penerbit.",
            created_at=NOW,
        )
        session.add(alert)
        await session.commit()
        alert_id = alert.id

        row = await session.get(MonitoringAlert, alert_id)
        await acknowledge_alert(session, row, actor_id=app.state.dataset.owner.id, now=NOW)
        await session.commit()

    async with app.state.session_factory() as session:
        row = await session.get(MonitoringAlert, alert_id)
        audit = await session.scalar(
            sa.select(AuditLog).where(AuditLog.action == "monitoring.alert_acknowledged")
        )
    assert row.acknowledged_at is not None
    assert audit is not None and audit.target_id == alert_id


# --- Endpoint -------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_monitoring_pemilik(app: Any, client: Any) -> None:
    reference = await _seed_reference(app)
    await _add_job(app, reference.id)

    response = await client.get(
        f"/api/v1/projects/{app.state.dataset.project.id}/monitoring",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["jobs"]) == 1
    assert body["alerts"] == []


@pytest.mark.asyncio
async def test_get_monitoring_orang_lain_ditolak(app: Any, client: Any) -> None:
    response = await client.get(
        f"/api/v1/projects/{app.state.dataset.project.id}/monitoring",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_run_now_memerlukan_proyek_terkirim(app: Any, client: Any) -> None:
    response = await client.post(
        f"/api/v1/projects/{app.state.dataset.project.id}/monitoring/run-now",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "APPROVAL_REQUIRED"


@pytest.mark.asyncio
async def test_run_now_membuat_alert_dan_mengembalikan_angka(app: Any, client: Any) -> None:
    reference = await _seed_reference(app)
    await _mark_submitted(app)
    await _add_job(app, reference.id)
    app.state.crossref = _client(RETRACTION_TAPE)

    response = await client.post(
        f"/api/v1/projects/{app.state.dataset.project.id}/monitoring/run-now",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 202
    body = response.json()
    assert body["checked"] == 1
    assert body["alerts_created"] == 1
    async with app.state.session_factory() as session:
        row = await session.get(Reference, reference.id)
    assert row.status == ReferenceStatus.PROBLEM


@pytest.mark.asyncio
async def test_run_now_orang_lain_ditolak(app: Any, client: Any) -> None:
    await _mark_submitted(app)
    response = await client.post(
        f"/api/v1/projects/{app.state.dataset.project.id}/monitoring/run-now",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_acknowledge_endpoint(app: Any, client: Any) -> None:
    reference = await _seed_reference(app)
    async with app.state.session_factory() as session:
        alert = MonitoringAlert(
            project_id=app.state.dataset.project.id,
            reference_id=reference.id,
            kind=MonitoringAlertKind.RETRACTION,
            message="Artikel ditarik oleh penerbit.",
            created_at=NOW,
        )
        session.add(alert)
        await session.commit()
        alert_id = alert.id

    first = await client.post(
        f"/api/v1/monitoring-alerts/{alert_id}/acknowledge",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    second = await client.post(
        f"/api/v1/monitoring-alerts/{alert_id}/acknowledge",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert first.status_code == 204
    assert second.status_code == 204
    async with app.state.session_factory() as session:
        row = await session.get(MonitoringAlert, alert_id)
    assert row.acknowledged_at is not None


@pytest.mark.asyncio
async def test_acknowledge_orang_lain_ditolak(app: Any, client: Any) -> None:
    reference = await _seed_reference(app)
    async with app.state.session_factory() as session:
        alert = MonitoringAlert(
            project_id=app.state.dataset.project.id,
            reference_id=reference.id,
            kind=MonitoringAlertKind.RETRACTION,
            message="Artikel ditarik oleh penerbit.",
            created_at=NOW,
        )
        session.add(alert)
        await session.commit()
        alert_id = alert.id

    response = await client.post(
        f"/api/v1/monitoring-alerts/{alert_id}/acknowledge",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_reverify_endpoint_membuat_job(app: Any, client: Any) -> None:
    reference = await _seed_reference(app, status=ReferenceStatus.REVIEW)

    response = await client.post(
        f"/api/v1/references/{reference.id}/reverify",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 202
    assert response.json() == {"reference_id": str(reference.id), "job_status": "queued"}
    assert await _count(app, MonitoringJob, MonitoringJob.reference_id == reference.id) == 1


@pytest.mark.asyncio
async def test_reverify_endpoint_mencatat_audit(app: Any, client: Any) -> None:
    reference = await _seed_reference(app, status=ReferenceStatus.REVIEW)

    response = await client.post(
        f"/api/v1/references/{reference.id}/reverify",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 202
    async with app.state.session_factory() as session:
        audit = await session.scalar(
            sa.select(AuditLog).where(AuditLog.action == "reference.reverified")
        )
    assert audit is not None
    assert audit.project_id == app.state.dataset.project.id
    assert audit.actor_id == app.state.dataset.owner.id
    assert audit.target_id == reference.id
    assert audit.metadata_ == {"scheduled": True}


@pytest.mark.asyncio
async def test_reverify_orang_lain_ditolak(app: Any, client: Any) -> None:
    reference = await _seed_reference(app)
    response = await client.post(
        f"/api/v1/references/{reference.id}/reverify",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403


# --- Integrasi Persetujuan Final -----------------------------------------------


@pytest.mark.asyncio
async def test_persetujuan_final_menjadwalkan_pemantauan(app: Any, client: Any) -> None:
    from test_final_approval import decisions_for, post_final_approval, prepare_final_approval

    await _seed_reference(app)
    ids = await prepare_final_approval(app)

    response = await post_final_approval(client, app, ids["run_id"], decisions_for(ids))

    assert response.status_code == 202
    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        run = await session.get(Run, ids["run_id"])
    assert run.status == RunStatus.COMPLETED
    assert project.status == ProjectStatus.SUBMITTED
    assert await _count(app, MonitoringJob) == 1
