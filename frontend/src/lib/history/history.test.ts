import assert from "node:assert/strict";
import test from "node:test";

import type {
  AuditLogItem,
  MonitoringJobItem,
  ProjectRunItem,
  Reference,
} from "@/lib/api/types";

import { summarizeAuditEntries } from "./audit";
import { DEMO_HISTORY_NOW, demoCompareData, demoHistoryData } from "./demo";
import { formatDateTimeWib } from "./format";
import { joinMonitoringReferences } from "./monitoring";
import {
  canConfirmDeletion,
  ownerCapabilities,
} from "./permissions";
import { buildVersionProgress, resolveFixedCodes } from "./progress";
import { summarizeHistory } from "./summary";

function makeRun(
  id: string,
  createdAt: string,
  findingCodes: string[],
  fixedCodes: string[] = [],
): ProjectRunItem {
  return {
    id,
    status: "completed",
    created_at: createdAt,
    penggugur_open: 0,
    catatan_open: findingCodes.length,
    finding_count: findingCodes.length,
    readiness_score: 50,
    revision_id: null,
    version_label: id,
    document_format: "docx",
    filename: `${id}.docx`,
    base_document_id: null,
    output_document_id: null,
    is_final: false,
    finding_codes: findingCodes,
    fixed_codes: fixedCodes,
  };
}

function makeReference(id: string): Reference {
  return {
    id,
    raw_text: "Santoso, B. (2024) — Contoh Artikel",
    doi: "10.5555/contoh.2024",
    title: "Contoh Artikel",
    authors: "Santoso, B.",
    year: 2024,
    journal: "Jurnal Contoh",
    status: "verified",
    verified_via: "crossref",
    metadata_match: null,
    retraction_note: null,
    checked_at: "2026-12-12T05:45:00Z",
  };
}

test("tanggal riwayat selalu memakai zona WIB", () => {
  assert.equal(
    formatDateTimeWib("2026-12-11T19:45:00Z"),
    "12 Des 2026, 02.45 WIB",
  );
});

test("progres v1 menuju v3 menghitung temuan yang tertangani", () => {
  const progress = buildVersionProgress([
    makeRun("v3", "2026-12-12T00:00:00Z", ["C"], ["B"]),
    makeRun("v1", "2026-12-10T00:00:00Z", ["A", "B", "C"]),
    makeRun("v2", "2026-12-11T00:00:00Z", ["B", "C"], ["A"]),
  ]);

  assert.deepEqual(
    progress.map((item) => item.run.id),
    ["v1", "v2", "v3"],
  );
  assert.equal(progress[0]?.progressPercent, 0);
  assert.equal(progress[1]?.progressPercent, 33);
  assert.equal(progress[2]?.progressPercent, 67);
});

test("fixed codes menggabungkan kode hilang dan kodeReported", () => {
  assert.deepEqual(
    resolveFixedCodes(["A", "B"], ["B"], ["C"]),
    ["A", "C"],
  );
  assert.deepEqual(
    buildVersionProgress([
      makeRun("v2", "2026-12-11T00:00:00Z", ["B"], ["A"]),
      makeRun("v1", "2026-12-10T00:00:00Z", ["A", "B"]),
    ])[1]?.fixedCodes,
    ["A"],
  );
});

test("temuan baru tidak mengurangi perbaikan sejak versi awal", () => {
  const progress = buildVersionProgress([
    makeRun("v2", "2026-12-11T00:00:00Z", ["B", "C"]),
    makeRun("v1", "2026-12-10T00:00:00Z", ["A", "B"]),
  ]);

  assert.equal(progress[1]?.fixedFromBaseline, 1);
});

test("ringkasan menampilkan final hanya bila ada run final", () => {
  const data = demoHistoryData();
  const summary = summarizeHistory(data, DEMO_HISTORY_NOW);
  assert.equal(summary.finalRun?.version_label, "v3");
  assert.equal(summary.finalApproverName, "Prof. Hendra Wijaya");
  assert.equal(summary.finalApprovedAt, "2026-12-11T19:35:00Z");

  const noFinal = summarizeHistory(
    { ...data, runs: data.runs.filter((run) => !run.is_final) },
    DEMO_HISTORY_NOW,
  );
  assert.equal(noFinal.finalRun, null);
  assert.equal(noFinal.finalApproverName, null);
});

test("ringkasan audit tidak membocorkan metadata mentah", () => {
  const entry: AuditLogItem = {
    id: "audit-1",
    action: "run.completed",
    actor: { id: "owner", full_name: "Pengusul", role: "pengusul" },
    target_type: "run",
    target_id: "run-1",
    metadata: { finding_count: 3, note_mentah: "jangan tampilkan" },
    created_at: "2026-12-12T05:45:00Z",
  };

  const summary = summarizeAuditEntries([entry])[0];
  assert.equal(summary?.summary, "Pemeriksaan selesai · 3 temuan tercatat");
  assert.equal("metadata" in (summary ?? {}), false);
  assert.equal(JSON.stringify(summary).includes("jangan tampilkan"), false);
});

test("monitoring joined dengan referensi memakai label status kanonik", () => {
  const job: MonitoringJobItem = {
    reference_id: "ref-1",
    next_run_at: "2026-12-13T05:00:00Z",
    last_run_at: "2026-12-12T05:45:00Z",
    last_status: "verified",
    is_active: true,
  };

  const [row] = joinMonitoringReferences([job], [makeReference("ref-1")]);
  assert.equal(row?.title, "Santoso, B. (2024) — Contoh Artikel");
  assert.equal(row?.statusLabel, "Terverifikasi");
  assert.equal(row?.statusTone, "success");
});

test("fallback referensi hilang tetap memakai status kanonik", () => {
  const job: MonitoringJobItem = {
    reference_id: "ref-hilang",
    next_run_at: "2026-12-13T05:00:00Z",
    last_run_at: null,
    last_status: "review",
    is_active: false,
  };

  const [row] = joinMonitoringReferences([job], []);
  assert.equal(row?.reference, null);
  assert.equal(row?.title, "Referensi tidak tersedia");
  assert.equal(row?.statusLabel, "Perlu Ditinjau");
  assert.equal(row?.statusTone, "warning");
});

test("konfirmasi hapus wajib dicentang manual", () => {
  assert.equal(canConfirmDeletion(false), false);
  assert.equal(canConfirmDeletion(true), true);
});

test("peninjau tidak mendapat aksi pemilik proyek", () => {
  const reviewer = ownerCapabilities("peninjau");
  assert.equal(reviewer.canDeleteProject, false);
  assert.equal(reviewer.canRunMonitoring, false);
  assert.equal(reviewer.canAcknowledgeAlert, false);
});

test("data demo riwayat dan perbandingan lengkap", () => {
  const data = demoHistoryData();
  const compare = demoCompareData();

  assert.deepEqual(
    data.runs.map((run) => run.version_label).sort(),
    ["v1", "v2", "v3"],
  );
  assert.equal(data.monitoring.jobs.length, 15);
  assert.ok(data.audit.length > 0);
  assert.ok(data.artifacts.some((artifact) => artifact.kind === "report_pdf"));
  assert.equal(data.project.status, "submitted");
  assert.equal(compare.diff.base.version_label, "v2");
  assert.equal(compare.diff.output.version_label, "v3");
  assert.equal(compare.diff.changes.length, 4);
});

test("data demo riwayat tidak memakai kata vonis terlarang", () => {
  const corpus = JSON.stringify(demoHistoryData()).toLowerCase();
  for (const forbidden of ["plagiat", "palsu", "dijamin lolos"]) {
    assert.equal(corpus.includes(forbidden), false, forbidden);
  }
});
