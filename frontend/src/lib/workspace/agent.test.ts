import assert from "node:assert/strict";
import test from "node:test";

import type { Run } from "@/lib/api/types";
import { DEMO_RUN } from "@/lib/tracking/demo";

import { buildAgentSteps, draftFormatFromProject } from "./agent";

const DEMO_PLAN = DEMO_RUN.plan ?? [];

test("buildAgentSteps_menandai_langkah_terakhir_sebagai_giliran_peneliti", () => {
  const run: Run = {
    ...DEMO_RUN,
    plan: DEMO_PLAN.map((step, index) => ({
      ...step,
      status: index === 0 ? "done" : "pending",
    })),
    status: "awaiting_approval",
  };
  const steps = buildAgentSteps(run, "docx");
  assert.equal(steps.length, 5);
  assert.equal(steps[0]?.note, "Word · Pasti");
  assert.equal(steps[3]?.note, "Menunggu giliran");
  assert.equal(steps[4]?.status, "running");
  assert.equal(steps[4]?.note, "Menunggu Anda");
});

test("buildAgentSteps_membedakan_pdf_perkiraan_pada_pengukuran", () => {
  const run: Run = {
    ...DEMO_RUN,
    plan: DEMO_PLAN.map((step, index) => ({
      ...step,
      status: index === 0 ? "done" : "done",
    })),
    status: "awaiting_approval",
  };
  const steps = buildAgentSteps(run, "pdf");
  assert.equal(steps[0]?.note, "PDF · Perkiraan");
  assert.equal(steps[1]?.note, "Kelengkapan & anggaran");
});

test("buildAgentSteps_mengurutkan_rencana_berdasarkan_nomor_langkah", () => {
  const run: Run = {
    ...DEMO_RUN,
    plan: [...DEMO_PLAN].reverse(),
    status: "awaiting_approval",
  };
  const steps = buildAgentSteps(run, "docx");
  assert.deepEqual(
    steps.map((step) => step.step),
    [1, 2, 3, 4, 5],
  );
});

test("draftFormatFromProject_mengenali_docx_pdf_atau_tanpa_dokumen", () => {
  assert.equal(
    draftFormatFromProject({ original_filename: "Draff.docx" }),
    "docx",
  );
  assert.equal(
    draftFormatFromProject({ original_filename: "DRAF.PDF" }),
    "pdf",
  );
  assert.equal(draftFormatFromProject(undefined), null);
});

test("buildAgentSteps_menandai_langkah_sepuluh_final_approval_selesai", () => {
  const run: Run = {
    ...DEMO_RUN,
    plan: [
      {
        action: "final_approval",
        label: "Persetujuan Final",
        status: "done",
        step: 10,
      },
    ],
    status: "completed",
  };
  const steps = buildAgentSteps(run, "docx");
  assert.equal(steps[0]?.step, 10);
  assert.equal(steps[0]?.status, "done");
  assert.equal(steps[0]?.note, "Selesai");
});
