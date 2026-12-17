import type {
  MonitoringAlert,
  MonitoringJob,
  MonitoringResponse,
  MonitoringRunNowResponse,
  Reference,
  ReferenceStatus,
} from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";

import { formatWibDateTime } from "./format";
import type {
  HistoryData,
  MonitoringAlertView,
  MonitoringRow,
  MonitoringView,
} from "./model";

export const MONITORING_STATUS_LABELS: Record<ReferenceStatus, string> = {
  problem: "Ditarik Penerbit",
  review: "Perlu Ditinjau",
  verified: "Terverifikasi",
};

export const MONITORING_STATUS_TONES: Record<ReferenceStatus, StatusTone> = {
  problem: "error",
  review: "warning",
  verified: "success",
};

const SOURCE_LABELS: Record<string, string> = {
  crossref: "Crossref",
  doaj: "DOAJ",
  openalex: "OpenAlex",
};

const ALERT_KIND_LABELS: Record<string, string> = {
  retraction: "Artikel ditarik penerbit",
  source_unavailable: "Sumber metadata tidak terjangkau",
};

export function monitoringSourceLabel(source: string | null): string {
  if (!source) {
    return "Belum terverifikasi";
  }
  return SOURCE_LABELS[source.toLowerCase()] ?? "Sumber terbuka";
}

export function monitoringAlertKindLabel(kind: string): string {
  return ALERT_KIND_LABELS[kind] ?? "Peringatan pemantauan";
}

/** Menyusun satu baris tabel pemantauan dari referensi dan job terkait. */
export function monitoringRowFromReference(
  reference: Reference,
  index: number,
  job: MonitoringJob | undefined,
): MonitoringRow {
  const authors = reference.authors?.trim();
  const year = reference.year;
  const base = authors && year !== null ? `${authors} (${year})` : reference.title ?? reference.raw_text;
  const detail = reference.journal?.trim() || reference.title?.trim() || reference.doi || "Metadata belum lengkap";
  return {
    citation: `#${index} ${base}`,
    detail,
    isActive: job?.is_active ?? false,
    lastCheckedLabel: formatWibDateTime(job?.last_run_at ?? reference.checked_at),
    referenceId: reference.id,
    source: monitoringSourceLabel(reference.verified_via),
    statusLabel: MONITORING_STATUS_LABELS[reference.status],
    statusTone: MONITORING_STATUS_TONES[reference.status],
  };
}

export function monitoringAlertView(alert: MonitoringAlert): MonitoringAlertView {
  return {
    acknowledged: alert.acknowledged_at !== null,
    acknowledgedLabel: alert.acknowledged_at
      ? formatWibDateTime(alert.acknowledged_at)
      : null,
    createdAtLabel: formatWibDateTime(alert.created_at),
    id: alert.id,
    kindLabel: monitoringAlertKindLabel(alert.kind),
    message: alert.message,
    referenceId: alert.reference_id,
  };
}

interface MonitoringViewInput {
  response: MonitoringResponse | null;
  references: Reference[];
  submitted: boolean;
  canRunNow: boolean;
  unavailable: boolean;
}

/** Menggabungkan job, referensi, dan alert server menjadi model tampilan jujur. */
export function buildMonitoringView({
  response,
  references,
  submitted,
  canRunNow,
  unavailable,
}: MonitoringViewInput): MonitoringView {
  const jobs = response?.jobs ?? [];
  const refsById = new Map(references.map((reference) => [reference.id, reference]));
  const indexById = new Map(references.map((reference, index) => [reference.id, index + 1]));
  const rows: MonitoringRow[] = [];
  for (const job of jobs) {
    const reference = refsById.get(job.reference_id);
    if (!reference) {
      continue;
    }
    rows.push(
      monitoringRowFromReference(
        reference,
        indexById.get(reference.id) ?? rows.length + 1,
        job,
      ),
    );
  }
  const checkedTimes = jobs
    .map((job) => job.last_run_at)
    .filter((value): value is string => Boolean(value))
    .sort();
  const lastCheckedAt = checkedTimes.length > 0 ? checkedTimes[checkedTimes.length - 1] ?? null : null;
  let notice: string | null = null;
  if (unavailable) {
    notice = "Endpoint pemantauan belum tersedia di server; status pemantauan tidak dapat dimuat.";
  } else if (!submitted) {
    notice = "Pemantauan pustaka dimulai setelah proyek terkirim dan diotorisasi Peninjau.";
  }
  const alerts = (response?.alerts ?? []).map(monitoringAlertView);
  return {
    activeJobs: jobs.filter((job) => job.is_active).length,
    alerts,
    available: !unavailable,
    canAcknowledge: canRunNow && alerts.some((alert) => !alert.acknowledged),
    canRunNow: canRunNow && submitted && !unavailable,
    lastCheckedAt,
    lastCheckedLabel: lastCheckedAt
      ? formatWibDateTime(lastCheckedAt)
      : "Belum ada pemeriksaan berkala",
    notice,
    rows,
    totalJobs: jobs.length,
  };
}

export function monitoringSummaryLabel(view: MonitoringView): string {
  if (!view.available) {
    return "Belum tersedia";
  }
  if (view.totalJobs === 0) {
    return "0 / 0 Aktif";
  }
  return `${view.activeJobs} / ${view.totalJobs} Aktif`;
}

export function monitoringDetailLabel(view: MonitoringView): string {
  if (!view.available) {
    return "Status pemantauan belum dapat dimuat dari server.";
  }
  if (view.totalJobs === 0) {
    return view.notice ?? "Belum ada rujukan yang dijadwalkan untuk dipantau.";
  }
  return `Cek berkala terakhir: ${view.lastCheckedLabel}`;
}

/** Pesan setelah tombol Cek Ulang Sekarang berhasil. */
export function runNowSuccessNotice(result: MonitoringRunNowResponse): string {
  const alertsNote =
    result.alerts_created > 0
      ? `${result.alerts_created} peringatan baru tercatat.`
      : "Tidak ada peringatan baru.";
  return `Cek ulang selesai: ${result.checked} rujukan diperiksa. ${alertsNote}`;
}

/** Mengganti tampilan pemantauan beserta kartu ringkasnya tanpa mengubah data lain. */
export function withMonitoring(
  data: HistoryData,
  view: MonitoringView,
): HistoryData {
  return {
    ...data,
    monitoring: view,
    summaryCards: data.summaryCards.map((card) =>
      card.key === "monitoring"
        ? {
            ...card,
            detail: monitoringDetailLabel(view),
            tone: view.activeJobs > 0 ? "success" : "neutral",
            value: monitoringSummaryLabel(view),
          }
        : card,
    ),
  };
}
