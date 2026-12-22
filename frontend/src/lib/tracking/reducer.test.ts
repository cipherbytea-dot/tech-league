import assert from "node:assert/strict";
import test from "node:test";

import type { PlanStep, Run, RunEvent } from "@/lib/api/types";
import {
  initialTrackingState,
  normalizePlan,
  trackingReducer,
} from "@/lib/tracking/reducer";

const PLAN: PlanStep[] = [
  { action: "measure_format", label: "Ukur format", status: "pending", step: 1 },
  { action: "check_compliance", label: "Periksa isi", status: "pending", step: 2 },
  { action: "query_crossref", label: "Cek pustaka", status: "pending", step: 3 },
];

function makeRun(overrides: Partial<Run> = {}): Run {
  return {
    catatan_open: 0,
    error: null,
    finished_at: null,
    goal: "Periksa proposal",
    id: "run-1",
    penggugur_open: 0,
    plan: PLAN,
    project_id: "project-1",
    readiness_score: null,
    started_at: "2026-12-12T08:00:00Z",
    status: "running",
    ...overrides,
  };
}

function makeEvent(
  seq: number,
  type: RunEvent["type"],
  payload: Record<string, unknown> = {},
  toolName: string | null = null,
): RunEvent {
  return {
    created_at: "2026-12-12T08:00:00Z",
    message: null,
    payload,
    seq,
    tool_name: toolName,
    type,
  };
}

function reset(run: Run = makeRun()) {
  return trackingReducer(initialTrackingState, { run, type: "reset" });
}

test("reset menormalkan plan tanpa status menjadi pending", () => {
  const run = makeRun({
    plan: [
      { action: "a", label: "Langkah A", step: 1 },
      { action: "b", label: "Langkah B", status: "done", step: 2 },
    ] as unknown as PlanStep[],
  });
  const state = reset(run);

  assert.equal(state.plan.length, 2);
  assert.equal(state.plan[0]?.status, "pending");
  assert.equal(state.plan[1]?.status, "done");
  assert.equal(state.connection, "connecting");
  assert.equal(state.loading, false);
});

test("normalizePlan membuang entri tanpa aksi atau nomor", () => {
  const plan = normalizePlan([
    { action: "a", label: "A", status: "done", step: 1 },
    { label: "Tanpa aksi", step: 2 },
    { action: "c", label: "C", status: "selesai", step: 3 },
  ]);

  assert.deepEqual(plan, [
    { action: "a", label: "A", status: "done", step: 1 },
    { action: "c", label: "C", status: "pending", step: 3 },
  ]);
});

test("normalizePlan mempertahankan reason aditif bila ada", () => {
  const plan = normalizePlan([
    { action: "a", label: "A", reason: "Alasan langkah", status: "pending", step: 1 },
    { action: "b", label: "B", reason: "   ", status: "pending", step: 2 },
  ]);

  assert.equal(plan[0]?.reason, "Alasan langkah");
  assert.equal("reason" in (plan[1] ?? {}), false);
});

test("normalizePlan mempertahankan estimated_ms aditif yang valid", () => {
  const plan = normalizePlan([
    { action: "a", label: "A", estimated_ms: 8000, status: "pending", step: 1 },
    { action: "b", label: "B", estimated_ms: -1, status: "pending", step: 2 },
    { action: "c", label: "C", estimated_ms: "cepat", status: "pending", step: 3 },
  ]);

  assert.equal(plan[0]?.estimated_ms, 8000);
  assert.equal("estimated_ms" in (plan[1] ?? {}), false);
  assert.equal("estimated_ms" in (plan[2] ?? {}), false);
});

test("normalizePlan mempertahankan skip_reason aditif bila ada", () => {
  const plan = normalizePlan([
    {
      action: "query_crossref",
      label: "Crossref",
      skip_reason: "Tidak ada daftar pustaka",
      status: "skipped",
      step: 1,
    },
    {
      action: "query_openalex",
      label: "OpenAlex",
      skip_reason: "   ",
      status: "skipped",
      step: 2,
    },
  ]);

  assert.equal(plan[0]?.skip_reason, "Tidak ada daftar pustaka");
  assert.equal("skip_reason" in (plan[1] ?? {}), false);
});

test("event plan delta hanya mengubah langkah yang disebut", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "plan", { status: "running", step: 2 }),
    type: "event",
  });

  assert.equal(state.plan[0]?.status, "pending");
  assert.equal(state.plan[1]?.status, "running");
  assert.equal(state.lastSeq, 1);
});

test("event plan array mengganti seluruh rencana", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "plan", {
      plan: [
        { action: "a", label: "A", status: "done", step: 1 },
        { action: "b", label: "B", status: "running", step: 2 },
      ],
    }),
    type: "event",
  });

  assert.equal(state.plan.length, 2);
  assert.equal(state.plan[0]?.status, "done");
  assert.equal(state.plan[1]?.status, "running");
});

test("event plan array parsial menambal langkah yang sudah ada", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "plan", {
      plan: [{ status: "done", step: 3 }],
    }),
    type: "event",
  });

  assert.equal(state.plan[2]?.status, "done");
  assert.equal(state.plan[2]?.label, "Cek pustaka");
});

test("tool_result memasangkan tool_call dan menyimpan durasi serta progres", () => {
  const called = trackingReducer(reset(), {
    event: makeEvent(1, "tool_call", {}, "query_crossref"),
    type: "event",
  });
  const state = trackingReducer(called, {
    event: makeEvent(
      2,
      "tool_result",
      {
        duration_ms: 610,
        eta_seconds: 20,
        progress: { checked_refs: 3, total_refs: 15 },
        status: "ok",
      },
      "query_crossref",
    ),
    type: "event",
  });

  assert.equal(state.trace.length, 1);
  assert.equal(state.trace[0]?.status, "ok");
  assert.equal(state.trace[0]?.durationMs, 610);
  assert.equal(state.trace[0]?.progress?.checkedRefs, 3);
  assert.deepEqual(state.progress, {
    checkedRefs: 3,
    etaSeconds: 20,
    totalRefs: 15,
  });
});

test("tool_result tanpa tool_call tetap dicatat sebagai jejak", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(
      1,
      "tool_result",
      { duration_ms: 120, status: "error" },
      "query_doaj",
    ),
    type: "event",
  });

  assert.equal(state.trace.length, 1);
  assert.equal(state.trace[0]?.status, "error");
  assert.equal(state.trace[0]?.finishedAt, state.trace[0]?.startedAt);
});

test("event dengan seq lama diabaikan", () => {
  const first = trackingReducer(reset(), {
    event: makeEvent(5, "plan", { status: "running", step: 1 }),
    type: "event",
  });
  const second = trackingReducer(first, {
    event: makeEvent(4, "plan", { status: "done", step: 1 }),
    type: "event",
  });

  assert.equal(second.lastSeq, 5);
  assert.equal(second.plan[0]?.status, "running");
});

test("event gate membuka Persetujuan Final dan menahan koneksi", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "gate", { gate: 2 }),
    type: "event",
  });

  assert.equal(state.pendingApproval, true);
  assert.equal(state.status, "awaiting_approval");
  assert.equal(state.connection, "connecting");
});

test("persetujuan menghapus estimasi waktu karena menunggu manusia", () => {
  const withEta = trackingReducer(reset(), {
    event: makeEvent(1, "status", {
      eta_seconds: 20,
      status: "running",
    }),
    type: "event",
  });
  assert.equal(withEta.progress.etaSeconds, 20);

  const gated = trackingReducer(withEta, {
    event: makeEvent(2, "gate", { gate: 1 }),
    type: "event",
  });

  assert.equal(gated.progress.etaSeconds, null);
  assert.equal(gated.progress.checkedRefs, null);
});

test("status terminal menutup koneksi", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "status", { status: "completed" }),
    type: "event",
  });

  assert.equal(state.status, "completed");
  assert.equal(state.connection, "closed");
});

test("status nonterminal memperbarui progres tanpa menutup koneksi", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "status", {
      progress: { checked_refs: 15, total_refs: 15 },
      status: "running",
    }),
    type: "event",
  });

  assert.equal(state.status, "running");
  assert.equal(state.connection, "connecting");
  assert.equal(state.progress.checkedRefs, 15);
});

test("error event menyimpan kode dan pesan", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "error", {
      error: { code: "CROSSREF_TIMEOUT", message: "Crossref tidak menjawab." },
    }),
    type: "event",
  });

  assert.equal(state.error?.code, "CROSSREF_TIMEOUT");
  assert.equal(state.error?.message, "Crossref tidak menjawab.");
});

test("pembatalan menandai run cancelled dan menutup koneksi", () => {
  const state = trackingReducer(reset(), { type: "cancel_requested" });

  assert.equal(state.status, "cancelled");
  assert.equal(state.connection, "closed");
  assert.equal(state.run?.status, "cancelled");
});

test("event thought dicatat sebagai jejak penalaran tanpa crash", () => {
  const state = trackingReducer(reset(), {
    event: {
      ...makeEvent(1, "thought", {
        source: "plan_work",
        summary: "Menyusun rencana kerja.",
        planner: "model",
      }),
      message: "Penalaran: Menyusun rencana kerja.",
    },
    type: "event",
  });

  assert.equal(state.trace.length, 1);
  assert.equal(state.trace[0]?.kind, "thought");
  assert.equal(state.trace[0]?.status, "info");
  assert.equal(state.lastSeq, 1);
});

test("event status llm_degraded menyalakan badge tanpa mengubah status run", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "status", {
      kind: "llm_degraded",
      degraded: true,
      code: "UPSTREAM_TIMEOUT",
    }),
    type: "event",
  });

  assert.equal(state.llmDegraded, true);
  assert.equal(state.status, "running");
  assert.equal(state.connection, "connecting");
  assert.equal(state.trace.length, 1);
});

test("event status biasa tidak menyalakan badge degradasi", () => {
  const state = trackingReducer(reset(), {
    event: makeEvent(1, "status", { status: "running" }),
    type: "event",
  });

  assert.equal(state.llmDegraded, false);
});

test("reset run baru menghapus badge degradasi", () => {
  const degraded = trackingReducer(reset(), {
    event: makeEvent(1, "status", {
      kind: "llm_degraded",
      degraded: true,
      code: "provider_not_configured",
    }),
    type: "event",
  });
  const nextRun = trackingReducer(degraded, {
    run: makeRun({ id: "run-2" }),
    type: "reset",
  });

  assert.equal(degraded.llmDegraded, true);
  assert.equal(nextRun.llmDegraded, false);
});
