import type { PlanStep, ToolMeta } from "@/lib/api/types";
import { formatEta } from "@/lib/tracking/format";
import { findToolLabel } from "@/lib/tracking/labels";
import type { RunProgress, TraceEntry } from "@/lib/tracking/reducer";

export interface PlanSummary {
  done: number;
  total: number;
  percent: number;
}

export function summarizePlan(plan: PlanStep[]): PlanSummary {
  const total = plan.length;
  const done = plan.filter((step) => step.status === "done").length;
  const percent = total === 0 ? 0 : Math.round((done / total) * 100);
  return { done, percent, total };
}

function latestEntry(
  trace: TraceEntry[],
  action: string,
): TraceEntry | null {
  for (let index = trace.length - 1; index >= 0; index -= 1) {
    const entry = trace[index];
    if (entry && entry.toolName === action) {
      return entry;
    }
  }
  return null;
}

export function stageNote(
  step: PlanStep,
  trace: TraceEntry[],
  tools: ToolMeta[],
): string {
  if (step.status === "pending") {
    return "Menunggu giliran";
  }
  if (step.status === "skipped") {
    const reason = step.skip_reason?.trim();
    return reason ? reason : "Dilewati pada pemeriksaan ini";
  }

  const entry = latestEntry(trace, step.action);
  if (entry?.message) {
    return entry.message;
  }
  if (step.status === "running") {
    return "Sedang berjalan";
  }
  return findToolLabel(step.action, tools) ?? "Langkah selesai";
}

export function stageDurationMs(
  trace: TraceEntry[],
  action: string,
): number | null {
  let total = 0;
  let found = false;

  for (const entry of trace) {
    if (entry.toolName !== action || entry.durationMs === null) {
      continue;
    }
    total += entry.durationMs;
    found = true;
  }

  return found ? total : null;
}

export function referencesProgressLabel(progress: RunProgress): string | null {
  if (progress.checkedRefs === null || progress.totalRefs === null) {
    return null;
  }
  return `${progress.checkedRefs} dari ${progress.totalRefs} rujukan telah diperiksa`;
}

export function etaProgressLabel(progress: RunProgress): string | null {
  const eta = formatEta(progress.etaSeconds);
  return eta ? `Estimasi sisa waktu: ${eta}` : null;
}

export function estimateLabel(value: number | null): string | null {
  if (value === null || value < 0) {
    return null;
  }
  if (value < 1000) {
    return `${Math.round(value)} md`;
  }

  const totalSeconds = Math.round(value / 1000);
  if (totalSeconds < 60) {
    return `${totalSeconds} dtk`;
  }

  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  if (minutes < 60) {
    return seconds > 0 ? `${minutes} mnt ${seconds} dtk` : `${minutes} mnt`;
  }

  const hours = Math.floor(minutes / 60);
  const restMinutes = minutes % 60;
  return restMinutes > 0
    ? `${hours} jam ${restMinutes} mnt`
    : `${hours} jam`;
}

export function totalEstimatedMs(plan: PlanStep[]): number | null {
  let total = 0;
  let found = false;
  for (const step of plan) {
    if (typeof step.estimated_ms === "number" && step.estimated_ms >= 0) {
      total += step.estimated_ms;
      found = true;
    }
  }
  return found ? total : null;
}
