import type {
  PlanStep,
  ProjectDetail,
  Run,
  RunEvent,
  RunEventType,
  ToolMeta,
} from "@/lib/api/types";
import { DEMO_SCHEME_NAMES } from "@/lib/demoSchemes";

export const DEMO_PROJECT_ID = "demo-pdp-2026";
export const DEMO_RUN_ID = "demo-run-01";

const BASE_TIME = Date.parse("2026-12-12T12:58:00Z");
const TOTAL_REFERENCES = 15;

const DEMO_PLAN: PlanStep[] = [
  {
    step: 1,
    action: "measure_format",
    label: "Pembacaan Struktur & Format Naskah (DOCX)",
    status: "pending",
  },
  {
    step: 2,
    action: "check_compliance",
    label: "Pemeriksaan Kelengkapan Bagian & Anggaran",
    status: "pending",
  },
  {
    step: 3,
    action: "query_crossref",
    label: "Verifikasi Rantai Pustaka (15 Rujukan)",
    status: "pending",
  },
  {
    step: 4,
    action: "triage_and_score",
    label: "Penyusunan Ringkasan Triase & Saran Perbaikan",
    status: "pending",
  },
  {
    step: 5,
    action: "final_approval",
    label: "Persetujuan Final",
    status: "pending",
  },
];

export const DEMO_PROJECT: ProjectDetail = {
  id: DEMO_PROJECT_ID,
  title:
    "Deteksi Dini Kualitas Air Tambak Berbasis Sensor IoT Hemat Daya",
  scheme_code: "PDP-2026",
  scheme_name: DEMO_SCHEME_NAMES["PDP-2026"],
  institution: "Universitas Contoh",
  status: "checking",
  deadline_at: "2026-12-25T16:59:00Z",
  deadline_label: "25 Des 2026, 23.59 WIB",
  days_remaining_wib: 14,
  penggugur_open: 3,
  catatan_open: 5,
  readiness_score: 15,
  latest_run_id: DEMO_RUN_ID,
  data_consent_at: "2026-12-12T12:40:00Z",
  retention_expires_at: "2026-12-19T12:40:00Z",
  created_at: "2026-12-12T12:30:00Z",
  updated_at: "2026-12-12T12:58:00Z",
  awaiting_approval: false,
  documents: [
    {
      id: "demo-draft-v1",
      kind: "draft",
      version_label: "v2",
      original_filename: "Draf_Proposal_v2.docx",
      size_bytes: 184320,
      page_count: 18,
      note: null,
      created_at: "2026-12-12T12:45:00Z",
    },
  ],
};

export const DEMO_RUN: Run = {
  id: DEMO_RUN_ID,
  project_id: DEMO_PROJECT_ID,
  status: "running",
  goal: "Periksa proposal saya terhadap panduan ini. Pastikan semua pustaka saya nyata dan masih valid. Saya mau kirim lusa.",
  plan: DEMO_PLAN,
  penggugur_open: 3,
  catatan_open: 5,
  readiness_score: 15,
  error: null,
  started_at: "2026-12-12T12:58:00Z",
  finished_at: null,
};

export const DEMO_TOOLS: ToolMeta[] = [
  {
    name: "read_document",
    label: "Membaca dokumen",
    category: "baca_berkas",
    deterministic: true,
    external: false,
  },
  {
    name: "measure_format",
    label: "Mengukur format",
    category: "baca_berkas",
    deterministic: true,
    external: false,
  },
  {
    name: "build_checklist",
    label: "Menyusun daftar periksa",
    category: "internal",
    deterministic: false,
    external: false,
  },
  {
    name: "check_compliance",
    label: "Memeriksa kepatuhan",
    category: "internal",
    deterministic: true,
    external: false,
  },
  {
    name: "crosscheck_citations",
    label: "Lintas-cek sitasi",
    category: "internal",
    deterministic: true,
    external: false,
  },
  {
    name: "check_numbers",
    label: "Memeriksa konsistensi angka",
    category: "internal",
    deterministic: true,
    external: false,
  },
  {
    name: "query_crossref",
    label: "Menanyakan Crossref",
    category: "api_eksternal",
    deterministic: false,
    external: true,
  },
  {
    name: "query_openalex",
    label: "Menanyakan OpenAlex",
    category: "api_eksternal",
    deterministic: false,
    external: true,
  },
  {
    name: "query_doaj",
    label: "Menanyakan DOAJ",
    category: "api_eksternal",
    deterministic: false,
    external: true,
  },
  {
    name: "find_replacement",
    label: "Mencari pengganti terverifikasi",
    category: "api_eksternal",
    deterministic: false,
    external: true,
  },
  {
    name: "write_revision",
    label: "Menulis revisi",
    category: "tulis_berkas",
    deterministic: true,
    external: false,
  },
  {
    name: "send_package",
    label: "Mengirim paket",
    category: "webhook",
    deterministic: false,
    external: true,
  },
];

export interface DemoScriptStep {
  delayMs: number;
  event: RunEvent;
}

let sequence = 0;
let elapsedMs = 0;
const script: DemoScriptStep[] = [];

interface PushInput {
  delayMs: number;
  type: RunEventType;
  toolName?: string | null;
  message: string;
  payload?: Record<string, unknown>;
}

function push({
  delayMs,
  type,
  toolName = null,
  message,
  payload = {},
}: PushInput) {
  sequence += 1;
  elapsedMs += delayMs;
  script.push({
    delayMs,
    event: {
      seq: sequence,
      type,
      tool_name: toolName,
      message,
      payload,
      created_at: new Date(BASE_TIME + elapsedMs).toISOString(),
    },
  });
}

function pushPlan(step: number, status: string) {
  push({
    delayMs: 220,
    type: "plan",
    message:
      status === "done"
        ? `Langkah ${step} selesai.`
        : `Langkah ${step} dimulai.`,
    payload: { step, status },
  });
}

function pushToolCall(toolName: string, message: string) {
  push({ delayMs: 260, type: "tool_call", toolName, message });
}

function pushToolResult(
  toolName: string,
  message: string,
  payload: Record<string, unknown>,
) {
  push({
    delayMs: 620,
    type: "tool_result",
    toolName,
    message,
    payload: { status: "ok", ...payload },
  });
}

function pushReference(index: number) {
  const progress = {
    checked_refs: index,
    total_refs: TOTAL_REFERENCES,
  };
  const etaSeconds = Math.max(4, 20 - index);
  const doi = `10.5555/telisik.2024.${String(index).padStart(2, "0")}`;

  if (index === 9) {
    pushToolCall("query_crossref", "Memeriksa Rujukan #9 di Crossref.");
    pushToolResult("query_crossref", "Rujukan #9 tidak ditemukan di Crossref.", {
      found: false,
      duration_ms: 280,
      progress,
      eta_seconds: etaSeconds,
    });
    pushToolCall("query_openalex", "Mencoba OpenAlex untuk Rujukan #9.");
    pushToolResult("query_openalex", "Rujukan #9 tidak ditemukan di OpenAlex.", {
      found: false,
      duration_ms: 310,
      progress,
      eta_seconds: etaSeconds,
    });
    pushToolCall("query_doaj", "Mencoba DOAJ untuk Rujukan #9.");
    pushToolResult("query_doaj", "Rujukan #9 ditemukan di DOAJ (sumber ketiga).", {
      found: true,
      duration_ms: 410,
      progress,
      eta_seconds: etaSeconds,
    });
    return;
  }

  pushToolCall("query_crossref", `Memeriksa Rujukan #${index} di Crossref.`);
  pushToolResult(
    "query_crossref",
    `Rujukan #${index} cocok di Crossref · DOI ${doi}`,
    {
      doi,
      duration_ms: 260 + index * 7,
      found: true,
      progress,
      eta_seconds: etaSeconds,
    },
  );
}

push({
  delayMs: 300,
  type: "plan",
  message: "Rencana kerja disusun untuk empat pemeriksaan.",
  payload: { step: 1, status: "running" },
});
pushToolCall("read_document", "Membaca struktur naskah DOCX.");
pushToolResult("read_document", "Struktur naskah terbaca: 18 halaman, 2 bagian.", {
  duration_ms: 420,
});
pushToolCall("measure_format", "Mengukur margin, huruf, dan spasi.");
pushToolResult(
  "measure_format",
  "Pengukuran margin dan spasi selesai (18 dari 20 halaman).",
  {
    confidence: "pasti",
    duration_ms: 610,
    progress: { checked_refs: 0, total_refs: TOTAL_REFERENCES },
    eta_seconds: 20,
  },
);
pushPlan(1, "done");
pushPlan(2, "running");
pushToolCall("check_compliance", "Memeriksa kelengkapan bagian dan anggaran.");
pushToolResult("check_compliance", "Enam bagian wajib dan plafon anggaran diperiksa.", {
  duration_ms: 380,
});
pushToolCall("check_numbers", "Menghitung konsistensi angka anggaran dan durasi.");
pushToolResult("check_numbers", "Angka anggaran dan durasi konsisten.", {
  duration_ms: 240,
});
pushPlan(2, "done");
pushPlan(3, "running");

for (let index = 1; index <= TOTAL_REFERENCES; index += 1) {
  pushReference(index);
}

pushPlan(3, "done");
pushPlan(4, "running");
push({
  delayMs: 380,
  type: "finding",
  message: "Temuan penggugur: margin kiri 2,54 cm; panduan meminta 3 cm.",
  payload: { code: "MARGIN_KIRI_MIN", severity: "penggugur" },
});
push({
  delayMs: 380,
  type: "finding",
  message: "Catatan: spasi baris 1,15; panduan meminta 1,5.",
  payload: { code: "SPASI_BARIS", severity: "catatan" },
});
push({
  delayMs: 380,
  type: "finding",
  message: "Catatan: 1 rujukan belum ditemukan di tiga sumber.",
  payload: { code: "REFERENCE_NOT_FOUND", severity: "catatan" },
});
pushPlan(4, "done");
pushPlan(5, "running");
push({
  delayMs: 320,
  type: "gate",
  message: "Persetujuan Final menunggu keputusan Anda untuk setiap temuan.",
  payload: { gate: 1 },
});
push({
  delayMs: 320,
  type: "status",
  message: "Pemeriksaan inti selesai. Menunggu Persetujuan Final.",
  payload: { status: "awaiting_approval" },
});

export const DEMO_SCRIPT: DemoScriptStep[] = script;
