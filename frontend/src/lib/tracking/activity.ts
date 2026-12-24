import type { PlanStep, RunStatus } from "@/lib/api/types";
import { isActiveRunStatus } from "@/lib/tracking/reducer";

export const DEFAULT_ACTIVITY_LABEL = "Sedang meninjau proposal…";

const ACTIVITY_LABELS: Record<string, string> = {
  read_document: "Sedang membaca dokumen…",
  measure_format: "Sedang mengukur format…",
  build_checklist: "Sedang menyusun daftar periksa…",
  check_compliance: "Sedang memeriksa kepatuhan…",
  crosscheck_citations: "Sedang meninjau sitasi…",
  check_numbers: "Sedang memeriksa angka…",
  query_crossref: "Sedang memverifikasi pustaka…",
  query_openalex: "Sedang memverifikasi pustaka…",
  query_doaj: "Sedang memverifikasi pustaka…",
  find_replacement: "Sedang mencari rujukan pengganti…",
};

function firstRunningStep(plan: PlanStep[]): PlanStep | null {
  let earliest: PlanStep | null = null;
  for (const step of plan) {
    if (step.status !== "running") {
      continue;
    }
    if (earliest === null || step.step < earliest.step) {
      earliest = step;
    }
  }
  return earliest;
}

export function activityLabelText(
  plan: PlanStep[],
  status: RunStatus | null,
): string | null {
  if (!isActiveRunStatus(status)) {
    return null;
  }
  const running = firstRunningStep(plan);
  if (running === null) {
    return DEFAULT_ACTIVITY_LABEL;
  }
  return ACTIVITY_LABELS[running.action] ?? DEFAULT_ACTIVITY_LABEL;
}
