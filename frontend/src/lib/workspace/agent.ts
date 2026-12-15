import type { PlanStep, PlanStepStatus, Run, RunStatus } from "@/lib/api/types";

import type { WorkspaceAgentStep } from "./model";

const STEP_NOTE_DONE: Record<string, string> = {
  measure_format: "Format terukur",
  check_compliance: "Kelengkapan & anggaran",
  crosscheck_citations: "Cek 2 arah selesai",
  check_numbers: "Cek 2 arah selesai",
  query_crossref: "3 sumber terbuka",
  query_openalex: "3 sumber terbuka",
  query_doaj: "3 sumber terbuka",
};

function noteForStep(
  step: PlanStep,
  status: PlanStepStatus,
  runStatus: RunStatus | null,
  draftFormat: "docx" | "pdf" | null,
): string {
  if (status === "done") {
    if (step.action === "measure_format") {
      if (draftFormat === "pdf") {
        return "PDF · Perkiraan";
      }
      if (draftFormat === "docx") {
        return "Word · Pasti";
      }
    }
    return STEP_NOTE_DONE[step.action] ?? "Selesai";
  }
  if (status === "running") {
    return runStatus === "awaiting_gate1" || runStatus === "awaiting_gate2"
      ? "Menunggu Anda"
      : "Berjalan";
  }
  if (status === "skipped") {
    return "Dilewati";
  }
  return "Menunggu giliran";
}

export function draftFormatFromProject(
  document: { original_filename: string } | undefined,
): "docx" | "pdf" | null {
  if (!document) {
    return null;
  }
  return document.original_filename.toLowerCase().endsWith(".pdf")
    ? "pdf"
    : "docx";
}

/**
 * Menyusun lima kartu langkah untuk Ruang Kerja audit dari rencana run.
 * Langkah terakhir yang masih menunggu gerbang ditampilkan sebagai giliran
 * pengusul, bukan pekerjaan agen yang sedang berjalan.
 */
export function buildAgentSteps(
  run: Run,
  draftFormat: "docx" | "pdf" | null,
): WorkspaceAgentStep[] {
  const plan = [...(run.plan ?? [])].sort(
    (left, right) => left.step - right.step,
  );
  const lastIndex = plan.length - 1;
  const awaiting =
    run.status === "awaiting_gate1" || run.status === "awaiting_gate2";
  return plan.map((step, index) => {
    let status = step.status;
    if (awaiting && index === lastIndex && status === "pending") {
      status = "running";
    }
    return {
      step: step.step,
      label: step.label,
      note: noteForStep(step, status, run.status, draftFormat),
      status,
    };
  });
}
