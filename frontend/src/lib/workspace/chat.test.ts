import assert from "node:assert/strict";
import test from "node:test";

import type { ChatMessage, ToolMeta } from "@/lib/api/types";
import type { TraceEntry } from "@/lib/tracking/reducer";

import { buildChatTimeline, canStartRunFor } from "./chat";
import type { WorkspaceAgentStep } from "./model";

const TOOLS: ToolMeta[] = [
  {
    name: "measure_format",
    category: "format",
    deterministic: true,
    external: false,
    label: "Ukur format",
  },
];

const MESSAGE_BEFORE: ChatMessage = {
  id: "m1",
  role: "user",
  content: "Fokus ke margin.",
  created_at: "2026-12-30T10:00:00Z",
};

const MESSAGE_AFTER: ChatMessage = {
  id: "m2",
  role: "assistant",
  content: "Pemeriksaan selesai. Ada 2 temuan.",
  created_at: "2026-12-30T10:10:00Z",
};

const STEPS: WorkspaceAgentStep[] = [
  {
    step: 1,
    label: "Mengukur format",
    note: "Word · Pasti",
    status: "done",
  },
];

const TRACE: TraceEntry[] = [
  {
    id: "event-1",
    seq: 1,
    kind: "thought",
    toolName: null,
    message: "Saya mulai membaca naskah.",
    status: "info",
    startedAt: "2026-12-30T10:01:00Z",
    finishedAt: null,
    durationMs: null,
    progress: null,
  },
  {
    id: "event-2",
    seq: 2,
    kind: "tool_call",
    toolName: "measure_format",
    message: "Mengukur format naskah.",
    status: "info",
    startedAt: "2026-12-30T10:02:00Z",
    finishedAt: null,
    durationMs: null,
    progress: null,
  },
  {
    id: "event-3",
    seq: 3,
    kind: "finding",
    toolName: null,
    message: "Margin kiri 2 cm, seharusnya 4 cm.",
    status: "info",
    startedAt: "2026-12-30T10:03:00Z",
    finishedAt: null,
    durationMs: null,
    progress: null,
  },
];

test("buildChatTimeline_menggabungkan_pesan_dan_jejak_agen_urut_waktu", () => {
  const timeline = buildChatTimeline({
    messages: [MESSAGE_BEFORE, MESSAGE_AFTER],
    steps: STEPS,
    trace: TRACE,
    tools: TOOLS,
    runStartedAt: "2026-12-30T10:00:30Z",
  });

  assert.deepEqual(
    timeline.map((entry) => entry.kind),
    ["message", "plan", "thought", "tool", "finding", "message"],
  );
  assert.equal(timeline[0]?.role, "user");
  assert.equal(timeline[1]?.label, "Langkah 1");
  assert.match(timeline[1]?.body ?? "", /Word · Pasti/);
  assert.equal(timeline[2]?.label, "Penalaran");
  assert.equal(timeline[3]?.tone, "neutral");
  assert.match(timeline[3]?.label ?? "", /FORMAT/);
  assert.equal(timeline[4]?.tone, "error");
  assert.equal(timeline.at(-1)?.role, "assistant");
});

test("buildChatTimeline_tanpa_run_menampilkan_pesan_saja", () => {
  const timeline = buildChatTimeline({
    messages: [MESSAGE_BEFORE],
    steps: [],
    trace: [],
    tools: TOOLS,
  });
  assert.equal(timeline.length, 1);
  assert.equal(timeline[0]?.body, "Fokus ke margin.");
});

test("buildChatTimeline_melewati_event_plan_agar_tidak_duplikat", () => {
  const timeline = buildChatTimeline({
    messages: [],
    steps: STEPS,
    trace: [
      {
        ...TRACE[0]!,
        id: "event-plan",
        kind: "plan",
        message: "Rencana disusun.",
      },
    ],
    tools: TOOLS,
    runStartedAt: "2026-12-30T10:00:30Z",
  });
  assert.equal(timeline.length, 1);
  assert.equal(timeline[0]?.kind, "plan");
});

test("canStartRunFor_menolak_saat_aktif_atau_proyek_terkunci", () => {
  assert.equal(
    canStartRunFor({
      active: false,
      hasProject: true,
      sending: false,
      starting: false,
      projectStatus: "needs_revision",
    }),
    true,
  );
  assert.equal(
    canStartRunFor({
      active: true,
      hasProject: true,
      sending: false,
      starting: false,
      projectStatus: "needs_revision",
    }),
    false,
  );
  assert.equal(
    canStartRunFor({
      active: false,
      hasProject: true,
      sending: false,
      starting: false,
      projectStatus: "archived",
    }),
    false,
  );
});
