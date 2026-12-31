import assert from "node:assert/strict";
import test from "node:test";

import type { Run } from "@/lib/api/types";
import { DEMO_RUN } from "@/lib/tracking/demo";

import { buildAgentSteps, draftFormatFromProject } from "./agent";

const DEMO_PLAN = DEMO_RUN.plan ?? [];

test("buildAgentSteps_mempertahankan_status_rencana_tanpa_memaksa_menunggu", () => {
  const run: Run = {
    ...DEMO_RUN,
    plan: [
      { action: "read_document", label: "Membaca dokumen", status: "done", step: 1 },
      { action: "measure_format", label: "Mengukur format", status: "done", step: 2 },
      {
        action: "final_approval",
        label: "Peninjauan hasil atas temuan pemeriksaan",
        status: "done",
        step: 13,
      },
    ],
    status: "completed",
  };
  const steps = buildAgentSteps(run, "docx");
  assert.equal(steps.length, 3);
  assert.equal(steps[0]?.note, "Struktur naskah terbaca");
  assert.equal(steps[1]?.note, "Word · Pasti");
  assert.equal(steps[2]?.status, "done");
  assert.equal(steps[2]?.note, "Diputuskan otomatis");
  assert.equal(
    steps.some((step) => step.note === "Menunggu Anda"),
    false,
  );
});

test("buildAgentSteps_menampilkan_langkah_berjalan_sebagai_berjalan", () => {
  const run: Run = {
    ...DEMO_RUN,
    plan: [
      { action: "read_document", label: "Membaca dokumen", status: "running", step: 1 },
    ],
    status: "running",
  };
  const steps = buildAgentSteps(run, "docx");
  assert.equal(steps[0]?.status, "running");
  assert.equal(steps[0]?.note, "Berjalan");
});

test("buildAgentSteps_membedakan_pdf_perkiraan_pada_pengukuran", () => {
  const run: Run = {
    ...DEMO_RUN,
    plan: DEMO_PLAN.map((step) => ({
      ...step,
      status: "done",
    })),
    status: "completed",
  };
  const steps = buildAgentSteps(run, "pdf");
  assert.equal(steps[0]?.note, "PDF · Perkiraan");
  assert.equal(steps[2]?.status, "done");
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

test("buildAgentSteps_menandai_langkah_final_approval_selesai", () => {
  const run: Run = {
    ...DEMO_RUN,
    plan: [
      {
        action: "final_approval",
        label: "Peninjauan hasil atas temuan pemeriksaan",
        status: "done",
        step: 13,
      },
    ],
    status: "completed",
  };
  const steps = buildAgentSteps(run, "docx");
  assert.equal(steps[0]?.step, 13);
  assert.equal(steps[0]?.status, "done");
  assert.equal(steps[0]?.note, "Diputuskan otomatis");
});
