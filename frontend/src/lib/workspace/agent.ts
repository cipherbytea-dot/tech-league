import type { PlanStep, PlanStepStatus, Run } from "@/lib/api/types";

import type { WorkspaceAgentStep } from "./model";

const STEP_NOTE_DONE: Record<string, string> = {
  read_document: "Struktur naskah terbaca",
  measure_format: "Format terukur",
  build_checklist: "Aturan siap dipakai",
  check_compliance: "Kelengkapan & anggaran",
  crosscheck_citations: "Cek 2 arah selesai",
  check_numbers: "Konsistensi angka diperiksa",
  query_crossref: "Rujukan diperiksa",
  query_openalex: "Rujukan diperiksa",
  query_doaj: "Rujukan diperiksa",
  triage_and_score: "Skor kesiapan dihitung",
  find_replacement: "Pencarian pengganti selesai",
  build_proposals: "Usulan perbaikan siap",
  final_approval: "Diputuskan otomatis",
  write_revision: "Berkas revisi ditulis",
  send_package: "Paket final terkirim",
};

function noteForStep(
  step: PlanStep,
  status: PlanStepStatus,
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
    return "Berjalan";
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
 * Menyusun kartu langkah untuk Ruang Kerja audit dari rencana run.
 * Status mengikuti rencana kanonik apa adanya; alur otomatis tidak memaksa
 * langkah Persetujuan Final menjadi "Menunggu Anda".
 */
export function buildAgentSteps(
  run: Run,
  draftFormat: "docx" | "pdf" | null,
): WorkspaceAgentStep[] {
  const plan = [...(run.plan ?? [])].sort(
    (left, right) => left.step - right.step,
  );
  return plan.map((step) => ({
    step: step.step,
    label: step.label,
    note: noteForStep(step, step.status, draftFormat),
    status: step.status,
  }));
}
