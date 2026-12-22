"""Pemantauan pascapengajuan: jadwal, cek ulang Crossref, dan peringatan.

Kontrak ``docs/KONTRAK_API.md`` §5.11 dan §6.13. Penjadwal bukan salah satu
dari dua belas alat kanonik. Pemantauan hanya berjalan untuk proyek terkirim di
dalam jendela retensi, bersifat baca-saja, dan tidak membutuhkan persetujuan tambahan.
Logika keputusan murni terhadap basis data setelah klien Crossref disuntik,
sehingga uji berjalan tanpa jaringan.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.db.models import (
    MonitoringAlert,
    MonitoringAlertKind,
    MonitoringJob,
    Project,
    Reference,
    ReferenceStatus,
    VerifiedVia,
)
from app.services.audit import record_audit
from app.services.cache import build_default_cache
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.http import UpstreamError
from app.services.openalex import OpenAlexClient
from app.services.reference_verification import (
    AUTHORS_THRESHOLD,
    JOURNAL_THRESHOLD,
    TITLE_THRESHOLD,
    ReferenceQuery,
    metadata_match,
)
from app.services.run_events import to_iso_z

logger = logging.getLogger("telisik.monitoring")

DEFAULT_INTERVAL_HOURS = 6.0
DEFAULT_POLL_SECONDS = 60.0
JOB_BATCH_LIMIT = 50
RETRACTION_MESSAGE = "Artikel ditarik oleh penerbit."
SOURCE_UNAVAILABLE_MESSAGE = "Sumber metadata tidak terjangkau; pemantauan dicoba lagi nanti."


@dataclass(frozen=True)
class MonitoringRunResult:
    """Hasil satu putaran pemantauan."""

    checked: int = 0
    alerts_created: int = 0


async def schedule_monitoring(
    session: AsyncSession,
    *,
    project: Project,
    reference_ids: list[uuid.UUID] | None = None,
    interval_hours: float = DEFAULT_INTERVAL_HOURS,
    only_verified: bool = True,
    now: datetime | None = None,
) -> int:
    """Buat atau aktifkan ulang job pemantauan untuk referensi proyek.

    ``reference_ids`` ``None`` berarti seluruh referensi proyek; dengan
    ``only_verified`` hanya referensi ``verified`` yang dijadwalkan. Proyek
    harus sudah terkirim melewati Persetujuan Final (dijaga pemanggil).
    """
    moment = now or _utc_now()
    statement = sa.select(Reference).where(Reference.project_id == project.id)
    if reference_ids is not None:
        statement = statement.where(Reference.id.in_(list(reference_ids)))
    if only_verified:
        statement = statement.where(Reference.status == ReferenceStatus.VERIFIED)

    references = list(await session.scalars(statement))
    for reference in references:
        job = await _find_job(session, project.id, reference.id)
        next_run_at = moment + timedelta(hours=interval_hours)
        if job is None:
            session.add(
                MonitoringJob(
                    project_id=project.id,
                    reference_id=reference.id,
                    next_run_at=next_run_at,
                    created_at=moment,
                )
            )
        elif not job.is_active:
            job.is_active = True
            job.next_run_at = next_run_at
    await session.flush()
    return len(references)


async def request_reverification(
    session: AsyncSession,
    *,
    project: Project,
    reference: Reference,
    now: datetime | None = None,
) -> MonitoringJob:
    """Tandai satu referensi untuk diverifikasi ulang segera.

    Dipakai ``POST /references/{id}/reverify``. Job dibuat atau diperbarui
    dengan ``next_run_at`` sekarang sehingga putaran pemantauan berikutnya
    mengambilnya, termasuk untuk referensi yang belum ``verified``.
    """
    moment = now or _utc_now()
    job = await _find_job(session, project.id, reference.id)
    if job is None:
        job = MonitoringJob(
            project_id=project.id,
            reference_id=reference.id,
            next_run_at=moment,
            created_at=moment,
        )
        session.add(job)
    else:
        job.is_active = True
        job.next_run_at = moment
    await session.flush()
    return job


async def run_due_jobs(
    session_factory: async_sessionmaker[AsyncSession],
    crossref: CrossrefClient,
    *,
    project_id: uuid.UUID | None = None,
    now: datetime | None = None,
    interval_hours: float = DEFAULT_INTERVAL_HOURS,
    limit: int = JOB_BATCH_LIMIT,
) -> MonitoringRunResult:
    """Jalankan job yang jatuh tempo, atau seluruh job satu proyek.

    ``project_id`` diberikan oleh endpoint ``run-now`` agar demo tidak menunggu
    jadwal. Satu job gagal tidak menghentikan job lain; galat dicatat tanpa isi
    proposal.
    """
    moment = now or _utc_now()
    async with session_factory() as session:
        statement = sa.select(MonitoringJob.id).where(MonitoringJob.is_active.is_(True))
        if project_id is not None:
            statement = statement.where(MonitoringJob.project_id == project_id)
        else:
            statement = statement.where(MonitoringJob.next_run_at <= moment)
        job_ids = list(
            await session.scalars(statement.order_by(MonitoringJob.next_run_at).limit(limit))
        )

    checked = 0
    alerts_created = 0
    for job_id in job_ids:
        try:
            created_alert = await _run_one_job(
                session_factory,
                crossref,
                job_id,
                moment,
                interval_hours,
            )
        except Exception:  # noqa: BLE001 - satu job gagal tidak boleh menghentikan putaran
            logger.exception("Job pemantauan %s gagal dijalankan.", job_id)
            continue
        checked += 1
        alerts_created += 1 if created_alert else 0
    return MonitoringRunResult(checked=checked, alerts_created=alerts_created)


async def _run_one_job(
    session_factory: async_sessionmaker[AsyncSession],
    crossref: CrossrefClient,
    job_id: uuid.UUID,
    moment: datetime,
    interval_hours: float,
) -> bool:
    """Cek ulang satu referensi dan perbarui job; kembalikan apakah alert baru ada."""
    async with session_factory() as session:
        job = await session.scalar(
            sa.select(MonitoringJob).where(MonitoringJob.id == job_id).with_for_update()
        )
        if job is None or not job.is_active:
            return False
        project = await session.get(Project, job.project_id)
        reference = await session.get(Reference, job.reference_id)
        if project is None or reference is None or not _within_retention(project, moment):
            await _deactivate(session, job)
            return False
        if not reference.doi:
            await _deactivate(session, job)
            return False

        try:
            result = await crossref.query(mode="doi", doi=reference.doi, force_refresh=True)
        except UpstreamError:
            created = await _ensure_alert(
                session,
                project,
                reference,
                MonitoringAlertKind.SOURCE_UNAVAILABLE,
                SOURCE_UNAVAILABLE_MESSAGE,
                moment,
            )
            _advance(job, reference.status, moment, interval_hours)
            await session.commit()
            return created

        alert_kind = _apply_result(reference, result, moment)
        created = False
        if alert_kind is not None:
            created = await _ensure_alert(
                session,
                project,
                reference,
                alert_kind,
                RETRACTION_MESSAGE,
                moment,
            )
        job.is_active = reference.status == ReferenceStatus.VERIFIED
        _advance(job, reference.status, moment, interval_hours)
        await session.commit()
        return created


def _apply_result(
    reference: Reference,
    result: dict[str, Any],
    moment: datetime,
) -> MonitoringAlertKind | None:
    """Terapkan hasil Crossref ke baris referensi; kembalikan jenis alert."""
    retraction = result.get("retraction")
    if isinstance(retraction, dict) and retraction.get("is_retracted"):
        reference.status = ReferenceStatus.PROBLEM
        reference.retraction_note = _retraction_note(retraction)
        _touch(reference, moment)
        return MonitoringAlertKind.RETRACTION

    candidate = _first_candidate(result)
    if candidate is not None:
        match = metadata_match(_reference_query(reference), candidate)
        if _match_is_verified(match):
            reference.status = ReferenceStatus.VERIFIED
            reference.verified_via = VerifiedVia.CROSSREF
            reference.metadata_match = match
            reference.retraction_note = None
    _touch(reference, moment)
    return None


def _first_candidate(result: dict[str, Any]) -> dict[str, Any] | None:
    candidates = result.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        return None
    candidate = candidates[0]
    if not isinstance(candidate, dict) or not candidate.get("title"):
        return None
    return candidate


def _reference_query(reference: Reference) -> ReferenceQuery:
    return ReferenceQuery(
        raw_text=reference.raw_text,
        doi=reference.doi,
        title=reference.title,
        authors=reference.authors,
        year=reference.year,
        journal=reference.journal,
    )


def _match_is_verified(match: dict[str, Any]) -> bool:
    return (
        float(match.get("title") or 0.0) >= TITLE_THRESHOLD
        and float(match.get("authors") or 0.0) >= AUTHORS_THRESHOLD
        and float(match.get("journal") or 0.0) >= JOURNAL_THRESHOLD
        and bool(match.get("year_match"))
    )


def _retraction_note(retraction: dict[str, Any]) -> str:
    notice = retraction.get("notice_doi")
    if notice:
        return f"{RETRACTION_MESSAGE} Pemberitahuan: {notice}."
    return RETRACTION_MESSAGE


async def _ensure_alert(
    session: AsyncSession,
    project: Project,
    reference: Reference,
    kind: MonitoringAlertKind,
    message: str,
    moment: datetime,
) -> bool:
    """Buat alert bila belum ada alert sejenis yang belum diakui."""
    existing = await session.scalar(
        sa.select(MonitoringAlert.id).where(
            MonitoringAlert.reference_id == reference.id,
            MonitoringAlert.kind == kind,
            MonitoringAlert.acknowledged_at.is_(None),
        )
    )
    if existing is not None:
        return False
    session.add(
        MonitoringAlert(
            project_id=project.id,
            reference_id=reference.id,
            kind=kind,
            message=message,
            created_at=moment,
        )
    )
    record_audit(
        session,
        project_id=project.id,
        action="monitoring.alert_created",
        target_type="reference",
        target_id=reference.id,
        actor_id=None,
        metadata={"kind": kind.value},
        now=moment,
    )
    await session.flush()
    return True


async def acknowledge_alert(
    session: AsyncSession,
    alert: MonitoringAlert,
    *,
    actor_id: uuid.UUID,
    now: datetime | None = None,
) -> None:
    """Tandai alert sudah diakui peneliti dan catat jejak audit."""
    moment = now or _utc_now()
    if alert.acknowledged_at is not None:
        return
    alert.acknowledged_at = moment
    record_audit(
        session,
        project_id=alert.project_id,
        action="monitoring.alert_acknowledged",
        target_type="monitoring_alert",
        target_id=alert.id,
        actor_id=actor_id,
        metadata={"kind": alert.kind.value},
        now=moment,
    )


async def project_monitoring(session: AsyncSession, project_id: uuid.UUID) -> dict[str, Any]:
    """Bentuk objek ``GET /projects/{id}/monitoring`` sesuai kontrak §5.11."""
    jobs = list(
        await session.scalars(
            sa.select(MonitoringJob)
            .where(MonitoringJob.project_id == project_id)
            .order_by(MonitoringJob.next_run_at, MonitoringJob.id)
        )
    )
    alerts = list(
        await session.scalars(
            sa.select(MonitoringAlert)
            .where(MonitoringAlert.project_id == project_id)
            .order_by(MonitoringAlert.created_at.desc(), MonitoringAlert.id)
        )
    )
    return {
        "jobs": [_job_payload(job) for job in jobs],
        "alerts": [_alert_payload(alert) for alert in alerts],
    }


def build_crossref_client(settings: Settings) -> CrossrefClient:
    """Klien Crossref aplikasi: mailto polite pool dan cache metadata 7 hari."""
    return CrossrefClient(
        mailto=settings.crossref_mailto,
        cache=build_default_cache(settings.metadata_cache_dir or None),
    )


def build_openalex_client(settings: Settings) -> OpenAlexClient:
    """Klien OpenAlex aplikasi: mailto + kunci API opsional, cache metadata 7 hari."""
    return OpenAlexClient(
        mailto=settings.openalex_mailto,
        api_key=settings.openalex_api_key or None,
        cache=build_default_cache(settings.metadata_cache_dir or None),
    )


def build_doaj_client(settings: Settings) -> DoajClient:
    """Klien DOAJ aplikasi: cache metadata 7 hari."""
    return DoajClient(
        cache=build_default_cache(settings.metadata_cache_dir or None),
    )


def build_metadata_clients(settings: Settings) -> tuple[CrossrefClient, OpenAlexClient, DoajClient]:
    """Bangun ketiga klien metadata sekaligus untuk injeksi ke graf."""
    return (
        build_crossref_client(settings),
        build_openalex_client(settings),
        build_doaj_client(settings),
    )


async def monitoring_loop(
    session_factory: async_sessionmaker[AsyncSession],
    crossref: CrossrefClient,
    *,
    poll_seconds: float = DEFAULT_POLL_SECONDS,
    interval_hours: float = DEFAULT_INTERVAL_HOURS,
) -> None:
    """Putaran penjadwal latar; berhenti saat tugas dibatalkan saat shutdown."""
    while True:
        try:
            await run_due_jobs(
                session_factory,
                crossref,
                interval_hours=interval_hours,
            )
        except Exception:  # noqa: BLE001 - penjadwal tidak boleh mati karena satu putaran
            logger.exception("Putaran pemantauan gagal.")
        await asyncio.sleep(poll_seconds)


async def _find_job(
    session: AsyncSession,
    project_id: uuid.UUID,
    reference_id: uuid.UUID,
) -> MonitoringJob | None:
    return await session.scalar(
        sa.select(MonitoringJob).where(
            MonitoringJob.project_id == project_id,
            MonitoringJob.reference_id == reference_id,
        )
    )


async def _deactivate(session: AsyncSession, job: MonitoringJob) -> None:
    job.is_active = False
    await session.commit()


def _advance(
    job: MonitoringJob,
    status: ReferenceStatus,
    moment: datetime,
    interval_hours: float,
) -> None:
    job.last_status = status
    job.last_run_at = moment
    job.next_run_at = moment + timedelta(hours=interval_hours)


def _touch(reference: Reference, moment: datetime) -> None:
    reference.checked_at = moment
    reference.updated_at = moment


def _within_retention(project: Project, moment: datetime) -> bool:
    if project.retention_expires_at is None:
        return True
    return _as_utc(project.retention_expires_at) > moment


def _job_payload(job: MonitoringJob) -> dict[str, Any]:
    return {
        "reference_id": str(job.reference_id),
        "next_run_at": to_iso_z(_as_utc(job.next_run_at)),
        "last_run_at": to_iso_z(_as_utc(job.last_run_at)) if job.last_run_at else None,
        "last_status": job.last_status.value if job.last_status else None,
        "is_active": job.is_active,
    }


def _alert_payload(alert: MonitoringAlert) -> dict[str, Any]:
    return {
        "id": str(alert.id),
        "reference_id": str(alert.reference_id),
        "kind": alert.kind.value,
        "message": alert.message,
        "acknowledged_at": (
            to_iso_z(_as_utc(alert.acknowledged_at)) if alert.acknowledged_at else None
        ),
        "created_at": to_iso_z(_as_utc(alert.created_at)),
    }


def _as_utc(value: datetime) -> datetime:
    """Anggap waktu tanpa zona sebagai UTC; SQLite mengembalikan waktu naif."""
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _utc_now() -> datetime:
    return datetime.now(UTC)
