"""Bangun paket ZIP untuk pengiriman final.

Paket memuat: proposal versi baru (DOCX), diff ringkas (JSON), laporan
kepatuhan ber-tanggal, dan penafian. Berkas asli tidak pernah disentuh.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.db.models import Artifact, ArtifactKind, Document, Project, Revision, Run
from app.services.storage import resolve_storage_path

DISCLAIMER = (
    "Hasil ini alat bantu pemeriksaan awal, bukan keputusan resmi lembaga pemberi proposal."
)
# ``backend/.local`` relatif terhadap akar backend, bukan direktori kerja proses.
STORAGE_ROOT = Path(__file__).resolve().parents[2] / ".local" / "packages"
PROPOSAL_FALLBACK = b"PLACEHOLDER_PROPOSAL_DOCX"


async def build_package(
    session: Any,
    run: Run,
    project: Project,
    revision: Revision,
    diff: list[dict[str, Any]],
    storage_root: str | Path | None = None,
) -> tuple[str, str]:
    """Bangun berkas ZIP paket dan kembalikan ``(path, sha256)``.

    Proposal diambil dari berkas dokumen keluaran revisi bila tersedia di
    penyimpanan; bila belum ada (misalnya subfase ``write_revision`` 4.1
    belum menulis berkas), dipakai isi penanda yang jelas agar paket tetap
    terbentuk dan bisa diuji tanpa menebak isi proposal.
    """
    base_version, output_version, proposal_bytes = await _resolve_proposal(
        session, revision, storage_root
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        package_name = f"paket_{run.id}.zip"
        package_path = tmp_path / package_name

        proposal_dest = tmp_path / "proposal_revisi.docx"
        proposal_dest.write_bytes(proposal_bytes)

        diff_path = tmp_path / "diff_ringkas.json"
        diff_data = {
            "run_id": str(run.id),
            "revision_id": str(revision.id),
            "base_version": base_version,
            "output_version": output_version,
            "changes": diff,
            "generated_at": datetime.now(UTC).isoformat(),
        }
        diff_path.write_text(json.dumps(diff_data, ensure_ascii=False, indent=2), encoding="utf-8")

        report_path = tmp_path / "laporan_kepatuhan.txt"
        report_path.write_text(
            _build_compliance_report(run, project, revision, diff), encoding="utf-8"
        )

        disclaimer_path = tmp_path / "PENAFIAN.txt"
        disclaimer_path.write_text(DISCLAIMER, encoding="utf-8")

        with zipfile.ZipFile(package_path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.write(proposal_dest, "proposal_revisi.docx")
            archive.write(diff_path, "diff_ringkas.json")
            archive.write(report_path, "laporan_kepatuhan.txt")
            archive.write(disclaimer_path, "PENAFIAN.txt")

        sha256 = hashlib.sha256(package_path.read_bytes()).hexdigest()

        STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
        final_path = STORAGE_ROOT / package_name
        shutil.copy2(package_path, final_path)

        return str(final_path), sha256


async def _resolve_proposal(
    session: Any,
    revision: Revision,
    storage_root: str | Path | None,
) -> tuple[str, str, bytes]:
    """Ambil label versi dan isi berkas proposal keluaran revisi."""
    output_document = await session.get(Document, revision.output_document_id)
    if output_document is None:
        return "N/A", "N/A", PROPOSAL_FALLBACK

    base_document = await session.get(Document, revision.base_document_id)
    base_version = (base_document.version_label if base_document else None) or "N/A"
    output_version = output_document.version_label or "N/A"

    storage_path = resolve_storage_path(output_document.storage_key, storage_root)
    if storage_path.exists() and storage_path.is_file():
        return base_version, output_version, storage_path.read_bytes()
    return base_version, output_version, PROPOSAL_FALLBACK


def _build_compliance_report(
    run: Run,
    project: Project,
    revision: Revision,
    diff: list[dict[str, Any]],
) -> str:
    """Bangun laporan kepatuhan ber-tanggal."""
    tenggat = project.deadline_at.strftime("%d %b %Y %H:%M WIB") if project.deadline_at else "N/A"
    scheme_line = (
        f"Skema: {project.scheme_name} ({project.scheme_code or '-'})"
        if project.scheme_name or project.scheme_code
        else None
    )
    lines = [
        "LAPORAN KEPATUHAN PROPOSAL",
        "=" * 50,
        f"Proyek: {project.title}",
        *([scheme_line] if scheme_line else []),
        f"Lembaga: {project.institution}",
        f"Tenggat: {tenggat}",
        f"Run ID: {run.id}",
        f"Revisi ID: {revision.id}",
        f"Tanggal laporan: {datetime.now(UTC).strftime('%d %b %Y %H:%M UTC')}",
        "",
        "RINGKASAN PERUBAHAN",
        "-" * 30,
    ]

    if diff:
        for change in diff:
            element = change.get("element", "unknown")
            before = change.get("before", "N/A")
            after = change.get("after", "N/A")
            finding_id = str(change.get("finding_id", "N/A"))
            lines.append(f"- {element}: {before} → {after} (temuan: {finding_id[:8]}...)")
    else:
        lines.append("Tidak ada perubahan (semua temuan ditolak atau tidak ada temuan).")

    lines.extend(["", "PENAFIAN", "-" * 30, DISCLAIMER])

    return "\n".join(lines)


async def save_package_artifact(
    session: Any,
    project: Project,
    run: Run,
    package_path: str,
    package_sha256: str,
    package_size: int,
) -> Artifact:
    """Simpan artifact ``package_zip`` ke database."""
    artifact = Artifact(
        project_id=project.id,
        run_id=run.id,
        kind=ArtifactKind.PACKAGE_ZIP,
        storage_key=package_path,
        sha256=package_sha256,
        size_bytes=package_size,
    )
    session.add(artifact)
    await session.flush()
    return artifact
