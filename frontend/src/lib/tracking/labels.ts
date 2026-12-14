import type {
  DocumentSummary,
  PlanStepStatus,
  RunStatus,
  ToolMeta,
} from "@/lib/api/types";

export const RUN_STATUS_LABELS: Record<RunStatus, string> = {
  queued: "Mengantre",
  running: "Agen Sedang Memeriksa",
  awaiting_gate1: "Menunggu Persetujuan Anda",
  awaiting_gate2: "Menunggu Peninjau",
  completed: "Pemeriksaan Selesai",
  rejected: "Ditolak Peninjau",
  failed: "Pemeriksaan Gagal",
  cancelled: "Dibatalkan",
};

export type StatusTone = "neutral" | "primary" | "success" | "warning" | "error";

export const RUN_STATUS_TONES: Record<RunStatus, StatusTone> = {
  queued: "neutral",
  running: "primary",
  awaiting_gate1: "warning",
  awaiting_gate2: "warning",
  completed: "success",
  rejected: "error",
  failed: "error",
  cancelled: "neutral",
};

export const PLAN_STATUS_LABELS: Record<PlanStepStatus, string> = {
  pending: "Menunggu",
  running: "Berjalan",
  done: "Selesai",
  skipped: "Dilewati",
};

export const PLAN_STATUS_TONES: Record<PlanStepStatus, StatusTone> = {
  pending: "neutral",
  running: "primary",
  done: "success",
  skipped: "neutral",
};

const TOOL_TAGS: Record<string, string> = {
  read_document: "DOKUMEN",
  measure_format: "FORMAT",
  build_checklist: "ATURAN",
  check_compliance: "KEPATUHAN",
  crosscheck_citations: "SITASI",
  check_numbers: "ANGKA",
  query_crossref: "CROSSREF",
  query_openalex: "OPENALEX",
  query_doaj: "DOAJ",
  find_replacement: "PUSTAKA",
  write_revision: "REVISI",
  send_package: "KIRIM",
};

const TOOL_LABELS: Record<string, string> = {
  read_document: "Membaca dokumen",
  measure_format: "Mengukur format",
  build_checklist: "Menyusun daftar periksa",
  check_compliance: "Memeriksa kepatuhan",
  crosscheck_citations: "Lintas-cek sitasi",
  check_numbers: "Memeriksa konsistensi angka",
  query_crossref: "Menanyakan Crossref",
  query_openalex: "Menanyakan OpenAlex",
  query_doaj: "Menanyakan DOAJ",
  find_replacement: "Mencari pengganti terverifikasi",
  write_revision: "Menulis revisi",
  send_package: "Mengirim paket",
};

export function toolTag(toolName: string | null): string {
  if (!toolName) {
    return "PROSES";
  }
  return TOOL_TAGS[toolName] ?? toolName.toUpperCase();
}

export function findToolLabel(
  toolName: string | null,
  tools: ToolMeta[],
): string | null {
  if (!toolName) {
    return null;
  }
  const meta = tools.find((tool) => tool.name === toolName);
  return meta?.label ?? TOOL_LABELS[toolName] ?? null;
}

export function toolLabel(toolName: string | null, tools: ToolMeta[]): string {
  if (!toolName) {
    return "Langkah internal";
  }
  return findToolLabel(toolName, tools) ?? toolName;
}

export function toolCategoryLabel(category: string): string {
  switch (category) {
    case "baca_berkas":
      return "Baca berkas";
    case "internal":
      return "Internal";
    case "api_eksternal":
      return "API eksternal";
    case "tulis_berkas":
      return "Tulis berkas";
    case "webhook":
      return "Webhook";
    default:
      return category;
  }
}

export function documentVersionLabel(document: DocumentSummary): string {
  const version = document.version_label ?? "v1";
  const isPdf = document.original_filename.toLowerCase().endsWith(".pdf");
  return `${version} · ${isPdf ? "PDF (perkiraan)" : "Word (ukuran pasti)"}`;
}
