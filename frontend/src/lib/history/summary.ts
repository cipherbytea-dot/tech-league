import type { ArtifactItem, ProjectRunItem } from "@/lib/api/types";

import { retentionDays } from "./format";
import type { HistoryData } from "./model";

export interface HistorySummary {
  latestRun: ProjectRunItem | null;
  finalRun: ProjectRunItem | null;
  finalApproverName: string | null;
  finalApprovedAt: string | null;
  reportArtifact: ArtifactItem | null;
  activeMonitoring: number;
  totalMonitoring: number;
  latestMonitoringAt: string | null;
  retentionDays: number | null;
}

function latestRun(runs: ProjectRunItem[]): ProjectRunItem | null {
  return [...runs].sort((left, right) =>
    right.created_at.localeCompare(left.created_at),
  )[0] ?? null;
}

export function retentionLabel(summary: HistorySummary): string {
  if (summary.retentionDays === null) {
    return "Tidak tersedia";
  }
  if (summary.retentionDays === 0) {
    return "Hari ini";
  }
  return `${summary.retentionDays} hari tersisa`;
}

export function summarizeHistory(
  data: HistoryData,
  now = new Date(),
): HistorySummary {
  const latest = latestRun(data.runs);
  const final = data.runs.find((run) => run.is_final) ?? null;
  const approval =
    final === null
      ? null
      : [...data.audit]
          .filter(
            (entry) =>
              entry.action === "final_approval.decided" &&
              entry.target_id === final.id,
          )
          .sort((left, right) =>
            right.created_at.localeCompare(left.created_at),
          )[0] ?? null;
  const report =
    data.artifacts.find((artifact) => artifact.kind === "report_pdf") ?? null;
  const latestMonitoringAt = [...data.monitoring.jobs]
    .map((job) => job.last_run_at)
    .filter((value): value is string => value !== null)
    .sort()
    .at(-1) ?? null;
  return {
    activeMonitoring: data.monitoring.jobs.filter((job) => job.is_active).length,
    finalApprovedAt: approval?.created_at ?? null,
    finalApproverName: approval?.actor.full_name ?? null,
    finalRun: final,
    latestMonitoringAt,
    latestRun: latest,
    reportArtifact: report,
    retentionDays: retentionDays(data.project.retention_expires_at, now),
    totalMonitoring: data.monitoring.jobs.length,
  };
}
