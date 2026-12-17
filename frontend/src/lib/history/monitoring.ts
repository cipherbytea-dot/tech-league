import type {
  MonitoringJobItem,
  Reference,
  ReferenceStatus,
} from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";
import {
  REFERENCE_STATUS_LABELS,
  REFERENCE_STATUS_TONES,
  referenceDisplayTitle,
  referenceListBadge,
  sourceName,
} from "@/lib/workspace/references";

export interface MonitoringReferenceRow {
  job: MonitoringJobItem;
  reference: Reference | null;
  title: string;
  doi: string | null;
  source: string;
  status: ReferenceStatus | null;
  statusLabel: string;
  statusTone: StatusTone;
}

function fallbackStatus(
  status: ReferenceStatus | null,
): { label: string; tone: StatusTone } {
  if (!status) {
    return { label: "Belum diperiksa", tone: "neutral" };
  }
  return {
    label: REFERENCE_STATUS_LABELS[status],
    tone: REFERENCE_STATUS_TONES[status],
  };
}

export function joinMonitoringReferences(
  jobs: MonitoringJobItem[],
  references: Reference[],
): MonitoringReferenceRow[] {
  const byId = new Map(references.map((reference) => [reference.id, reference]));
  return jobs.map((job) => {
    const reference = byId.get(job.reference_id) ?? null;
    if (reference) {
      const badge = referenceListBadge(reference);
      return {
        doi: reference.doi,
        job,
        reference,
        source: sourceName(reference.verified_via),
        status: reference.status,
        statusLabel: badge.label,
        statusTone: badge.tone,
        title: referenceDisplayTitle(reference),
      };
    }
    const badge = fallbackStatus(job.last_status);
    return {
      doi: null,
      job,
      reference: null,
      source: "Sumber terbuka",
      status: job.last_status,
      statusLabel: badge.label,
      statusTone: badge.tone,
      title: "Referensi tidak tersedia",
    };
  });
}
