import type { AuditActor, AuditEntry, Role } from "@/lib/api/types";

import { formatWibDateTime } from "./format";
import type { AuditEntryView } from "./model";

type Metadata = Record<string, unknown>;
type ActionFormatter = (metadata: Metadata) => string;

const KIND_LABELS: Record<string, string> = {
  draft: "draf",
  endorsement: "halaman pengesahan",
  guide: "panduan",
};

const FORMAT_LABELS: Record<string, string> = {
  docx: "docx",
  pdf: "pdf",
};

function safeVersion(value: unknown): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const trimmed = value.trim();
  return /^v[1-9][0-9]*$/i.test(trimmed) ? trimmed.toLowerCase() : null;
}

function safeCount(value: unknown): number | null {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    return null;
  }
  return value;
}

function safeChoice(value: unknown, allowed: Record<string, string>): string | null {
  if (typeof value !== "string") {
    return null;
  }
  return allowed[value.trim().toLowerCase()] ?? null;
}

function versionsFrom(metadata: Metadata): string | null {
  const base = safeVersion(metadata.base_version ?? metadata.from_version);
  const output = safeVersion(metadata.output_version ?? metadata.to_version ?? metadata.version_label);
  if (base && output) {
    return `${base} → ${output}`;
  }
  return output;
}

const ACTION_FORMATTERS: Record<string, ActionFormatter> = {
  "consent.granted": () => "Memberikan persetujuan pemrosesan data",
  "document.uploaded": (metadata) => {
    const kind = safeChoice(metadata.kind, KIND_LABELS);
    const version = safeVersion(metadata.version_label);
    const format = safeChoice(metadata.format, FORMAT_LABELS);
    const noun = kind === "draf" && version ? `draf ${version}` : kind ? kind : "dokumen";
    const suffix = format ? ` (.${format})` : "";
    const consent =
      metadata.consent === true ? " dengan persetujuan pemrosesan data" : "";
    return `Mengunggah ${noun}${suffix}${consent}`;
  },
  "gate1.decided": (metadata) => {
    const approved = safeCount(metadata.approved ?? metadata.finding_count);
    const range = versionsFrom(metadata);
    if (approved !== null && range) {
      return `Menyetujui ${approved} perubahan ${range} pada halaman Persetujuan`;
    }
    if (approved !== null) {
      return `Memutuskan ${approved} temuan pada Gerbang 1`;
    }
    return "Menyimpan keputusan Gerbang 1";
  },
  "gate1_skipped_no_findings": () => "Melewati Gerbang 1 karena tidak ada temuan",
  "gate2.authorized": (metadata) => {
    const version = versionsFrom(metadata);
    return version
      ? `Mengesahkan berkas akhir ${version} dan mencatat ke Riwayat`
      : "Mengesahkan berkas akhir dan mencatat ke Riwayat";
  },
  "gate2.rejected": () => "Menolak pengiriman paket",
  "monitoring.alert_acknowledged": () => "Mengakui peringatan pemantauan pustaka",
  "monitoring.alert_created": () => "Mencatat peringatan pemantauan pustaka",
  "package.sent": () => "Mengirim paket final ke kotak uji",
  "project.created": () => "Membuat proyek",
  "project.updated": () => "Memperbarui data proyek",
  "reference.reverified": () => "Meminta verifikasi ulang referensi",
  "revision.written": () => "Menulis revisi versi baru tanpa menimpa berkas asli",
  "run.cancelled": () => "Membatalkan pemeriksaan agen",
  "run.completed": (metadata) => {
    const checked = safeCount(metadata.references_checked ?? metadata.checked);
    return checked !== null
      ? `Menyelesaikan cek ${checked} pustaka (Crossref → OpenAlex → DOAJ)`
      : "Menyelesaikan pemeriksaan agen";
  },
  "run.failed": () => "Pemeriksaan agen gagal",
  "run.started": () => "Memulai pemeriksaan agen",
  "share.created": () => "Membuat tautan baca-saja",
  "share.revoked": () => "Mencabut tautan baca-saja",
};

/**
 * Menyusun ringkasan tindakan audit dari kode aksi dan metadata yang aman.
 * Metadata bebas (misalnya teks proposal) tidak pernah dimasukkan ke keluaran.
 */
export function sanitizeAuditAction(
  action: string,
  metadata: Record<string, unknown> | null | undefined,
): string {
  const formatter = ACTION_FORMATTERS[action];
  if (!formatter) {
    return "Aktivitas sistem tercatat";
  }
  return formatter(metadata ?? {});
}

const ROLE_LABELS: Record<Role, string> = {
  pengusul: "Pengusul",
  peninjau: "Peninjau",
};

/** Label pelaku: agen bila tanpa aktor, selain itu peran dan nama. */
export function auditActorLabel(actor: AuditActor | null | undefined): string {
  if (!actor) {
    return "Agen Telisik";
  }
  const role = ROLE_LABELS[actor.role] ?? "Pengguna";
  const name = actor.full_name.trim() || "Tanpa nama";
  return `${role} · ${name}`;
}

export function auditEntryView(entry: AuditEntry): AuditEntryView {
  return {
    actionLabel: sanitizeAuditAction(entry.action, entry.metadata),
    actorLabel: auditActorLabel(entry.actor),
    createdAt: entry.created_at,
    id: entry.id,
    timeLabel: formatWibDateTime(entry.created_at),
  };
}

export function auditEntryViews(entries: AuditEntry[]): AuditEntryView[] {
  return entries.map(auditEntryView);
}
