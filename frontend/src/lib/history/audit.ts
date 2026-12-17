import type { AuditLogItem, Role } from "@/lib/api/types";

export interface AuditSummary {
  id: string;
  action: string;
  actorName: string;
  actorRole: Role | null;
  targetType: string | null;
  summary: string;
  createdAt: string;
}

const ACTION_SUMMARIES: Record<string, string> = {
  "project.created": "Proyek dibuat",
  "project.updated": "Data proyek diperbarui",
  "consent.granted": "Persetujuan pemrosesan data dicatat",
  "document.uploaded": "Dokumen baru diunggah",
  "run.started": "Pemeriksaan dimulai",
  "run.completed": "Pemeriksaan selesai",
  "run.failed": "Pemeriksaan tidak selesai",
  "run.cancelled": "Pemeriksaan dibatalkan",
  "gate1.decided": "Keputusan temuan pengusul dicatat",
  "gate1_skipped_no_findings": "Pemeriksaan lanjut tanpa temuan terbuka",
  "gate2.authorized": "Pengiriman disetujui oleh peninjau",
  "gate2.rejected": "Peninjau meminta revisi",
  "revision.written": "Versi revisi baru dibuat",
  "package.sent": "Paket akhir dikirim",
  "reference.reverified": "Verifikasi ulang pustaka dijadwalkan",
  "monitoring.alert_created": "Peringatan pemantauan dibuat",
  "monitoring.alert_acknowledged": "Peringatan pemantauan diakui",
  "share.created": "Tautan baca-saja dibuat",
  "share.revoked": "Tautan baca-saja dicabut",
  "artifact.report_generated": "Lampiran audit dibuat",
};

function numericMetadata(
  entry: AuditLogItem,
  key: string,
): number | null {
  const value = entry.metadata[key];
  return typeof value === "number" ? value : null;
}

function summaryFor(entry: AuditLogItem): string {
  const base = ACTION_SUMMARIES[entry.action] ?? "Aktivitas proyek dicatat";
  if (entry.action === "run.completed") {
    const count = numericMetadata(entry, "finding_count");
    return count === null ? base : `${base} · ${count} temuan tercatat`;
  }
  if (entry.action === "revision.written") {
    const changed = numericMetadata(entry, "changed");
    return changed === null ? base : `${base} · ${changed} perubahan`;
  }
  return base;
}

export function auditTargetLabel(targetType: string | null): string {
  if (targetType === "run") {
    return "Pemeriksaan";
  }
  if (targetType === "document") {
    return "Dokumen";
  }
  if (targetType === "reference") {
    return "Referensi";
  }
  if (targetType === "revision") {
    return "Revisi";
  }
  if (targetType === "artifact") {
    return "Artifact";
  }
  return "Proyek";
}

export function summarizeAuditEntries(
  entries: AuditLogItem[],
): AuditSummary[] {
  return entries.map((entry) => ({
    action: entry.action,
    actorName: entry.actor.full_name,
    actorRole: entry.actor.role,
    createdAt: entry.created_at,
    id: entry.id,
    summary: summaryFor(entry),
    targetType: entry.target_type,
  }));
}
