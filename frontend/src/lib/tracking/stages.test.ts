import assert from "node:assert/strict";
import test from "node:test";

import type { PlanStep } from "@/lib/api/types";
import {
  formatDurationMs,
  formatEta,
  formatToolDuration,
  formatWibTime,
} from "@/lib/tracking/format";
import {
  etaProgressLabel,
  referencesProgressLabel,
  stageDurationMs,
  stageNote,
  summarizePlan,
} from "@/lib/tracking/stages";
import type { TraceEntry } from "@/lib/tracking/reducer";

const PLAN: PlanStep[] = [
  { action: "measure_format", label: "Ukur format", status: "done", step: 1 },
  { action: "query_crossref", label: "Cek pustaka", status: "running", step: 2 },
  { action: "write_revision", label: "Tulis revisi", status: "pending", step: 3 },
];

const TRACE: TraceEntry[] = [
  {
    durationMs: 400,
    finishedAt: "2026-12-12T08:00:01Z",
    id: "tool-1",
    kind: "tool_call",
    message: null,
    progress: null,
    seq: 1,
    startedAt: "2026-12-12T08:00:00Z",
    status: "ok",
    toolName: "measure_format",
  },
  {
    durationMs: 610,
    finishedAt: "2026-12-12T08:00:03Z",
    id: "tool-2",
    kind: "tool_result",
    message: "Rujukan #3 cocok di Crossref.",
    progress: null,
    seq: 2,
    startedAt: "2026-12-12T08:00:02Z",
    status: "ok",
    toolName: "query_crossref",
  },
];

test("formatWibTime mengubah UTC ke WIB", () => {
  assert.equal(formatWibTime("2026-12-12T12:58:00Z"), "19:58:00");
  assert.equal(formatWibTime(""), "—");
  assert.equal(formatWibTime("bukan tanggal"), "—");
});

test("formatDurationMs memakai menit dan detik", () => {
  assert.equal(formatDurationMs(64000), "01:04");
  assert.equal(formatDurationMs(3661000), "01:01:01");
  assert.equal(formatDurationMs(380), "380 ms");
  assert.equal(formatDurationMs(null), "—");
  assert.equal(formatDurationMs(-1), "—");
});

test("formatToolDuration memilih milidetik atau detik", () => {
  assert.equal(formatToolDuration(610), "610 ms");
  assert.equal(formatToolDuration(1500), "1.5 dtk");
  assert.equal(formatToolDuration(null), null);
});

test("formatEta membulatkan ke detik atau menit", () => {
  assert.equal(formatEta(20), "~20 detik");
  assert.equal(formatEta(120), "~2 menit");
  assert.equal(formatEta(null), null);
  assert.equal(formatEta(-5), null);
});

test("summarizePlan menghitung langkah selesai dan persentase", () => {
  assert.deepEqual(summarizePlan(PLAN), { done: 1, percent: 33, total: 3 });
  assert.deepEqual(summarizePlan([]), { done: 0, percent: 0, total: 0 });
});

test("summarizePlan mengecualikan langkah skipped dari penyebut", () => {
  const plan: PlanStep[] = [
    ...Array.from({ length: 9 }, (_, index) => ({
      action: `langkah_${index + 1}`,
      label: `Langkah ${index + 1}`,
      status: "done" as const,
      step: index + 1,
    })),
    {
      action: "final_approval",
      label: "Memutuskan temuan",
      status: "running",
      step: 10,
    },
    {
      action: "query_openalex",
      label: "Cek OpenAlex",
      status: "skipped",
      step: 11,
    },
    { action: "query_doaj", label: "Cek DOAJ", status: "skipped", step: 12 },
  ];
  assert.deepEqual(summarizePlan(plan), { done: 9, percent: 90, total: 10 });
});

test("summarizePlan mencapai 100 persen saat semua langkah non-skipped selesai", () => {
  const plan: PlanStep[] = [
    ...Array.from({ length: 10 }, (_, index) => ({
      action: `langkah_${index + 1}`,
      label: `Langkah ${index + 1}`,
      status: "done" as const,
      step: index + 1,
    })),
    {
      action: "query_openalex",
      label: "Cek OpenAlex",
      status: "skipped",
      step: 11,
    },
    { action: "query_doaj", label: "Cek DOAJ", status: "skipped", step: 12 },
  ];
  assert.deepEqual(summarizePlan(plan), { done: 10, percent: 100, total: 10 });
});

test("summarizePlan aman bila semua langkah skipped", () => {
  const plan: PlanStep[] = [
    {
      action: "query_openalex",
      label: "Cek OpenAlex",
      status: "skipped",
      step: 1,
    },
    { action: "query_doaj", label: "Cek DOAJ", status: "skipped", step: 2 },
  ];
  assert.deepEqual(summarizePlan(plan), { done: 0, percent: 0, total: 0 });
});

test("stageNote memakai pesan hasil terakhir untuk langkah berjalan", () => {
  assert.equal(
    stageNote(PLAN[1] as PlanStep, TRACE, []),
    "Rujukan #3 cocok di Crossref.",
  );
  assert.equal(stageNote(PLAN[2] as PlanStep, TRACE, []), "Menunggu giliran");
  assert.equal(
    stageNote(
      { action: "triage_and_score", label: "Triase", status: "done", step: 4 },
      TRACE,
      [],
    ),
    "Langkah selesai",
  );
});

test("stageDurationMs menjumlahkan durasi alat yang sama", () => {
  const trace = [
    ...TRACE,
    { ...(TRACE[0] as TraceEntry), id: "tool-3", seq: 3 },
  ];

  assert.equal(stageDurationMs(trace, "measure_format"), 800);
  assert.equal(stageDurationMs(trace, "write_revision"), null);
});

test("label progres hanya muncul bila angka dari agen tersedia", () => {
  const empty = { checkedRefs: null, etaSeconds: null, totalRefs: null };

  assert.equal(referencesProgressLabel(empty), null);
  assert.equal(etaProgressLabel(empty), null);
  assert.equal(
    referencesProgressLabel({ ...empty, checkedRefs: 11, totalRefs: 15 }),
    "11 dari 15 rujukan telah diperiksa",
  );
  assert.equal(
    etaProgressLabel({ ...empty, etaSeconds: 20 }),
    "Estimasi sisa waktu: ~20 detik",
  );
});
