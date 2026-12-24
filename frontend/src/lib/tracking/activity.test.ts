import assert from "node:assert/strict";
import test from "node:test";

import type { PlanStep, RunStatus } from "@/lib/api/types";
import {
  activityLabelText,
  DEFAULT_ACTIVITY_LABEL,
} from "@/lib/tracking/activity";

const RUNNING_PLAN: PlanStep[] = [
  {
    action: "read_document",
    label: "Baca dokumen",
    status: "done",
    step: 1,
  },
  {
    action: "measure_format",
    label: "Ukur format",
    status: "running",
    step: 2,
  },
];

test("label aktivitas memetakan setiap aksi ke teks Indonesia", () => {
  const expected: Record<string, string> = {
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

  for (const [action, label] of Object.entries(expected)) {
    const plan: PlanStep[] = [
      { action, label: action, status: "running", step: 1 },
    ];
    assert.equal(activityLabelText(plan, "running"), label);
  }
});

test("label aktivitas memilih tahap running paling awal", () => {
  const plan: PlanStep[] = [
    {
      action: "query_crossref",
      label: "Crossref",
      status: "running",
      step: 7,
    },
    {
      action: "measure_format",
      label: "Format",
      status: "running",
      step: 2,
    },
  ];

  assert.equal(activityLabelText(plan, "running"), "Sedang mengukur format…");
});

test("label aktivitas memakai teks netral tanpa tahap running", () => {
  assert.equal(
    activityLabelText(
      [{ action: "read_document", label: "Baca", status: "done", step: 1 }],
      "running",
    ),
    DEFAULT_ACTIVITY_LABEL,
  );
  assert.equal(activityLabelText([], "queued"), DEFAULT_ACTIVITY_LABEL);
});

test("label aktivitas memakai teks netral untuk aksi tidak dikenal", () => {
  assert.equal(
    activityLabelText(
      [{ action: "aksi_baru", label: "Baru", status: "running", step: 1 }],
      "awaiting_approval",
    ),
    DEFAULT_ACTIVITY_LABEL,
  );
});

test("label aktivitas tidak tampil saat status null atau terminal", () => {
  const statuses: Array<RunStatus | null> = [
    null,
    "completed",
    "rejected",
    "failed",
    "cancelled",
  ];
  for (const status of statuses) {
    assert.equal(activityLabelText(RUNNING_PLAN, status), null);
  }
});
