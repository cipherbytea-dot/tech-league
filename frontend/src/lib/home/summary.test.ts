import assert from "node:assert/strict";
import test from "node:test";

import type { ProjectListItem } from "@/lib/api/types";
import {
  actionLabel,
  actionVariant,
  deadlineCountdown,
  deadlineDate,
  filterProjects,
  projectActionHref,
  schemeLabel,
  summarizeProjects,
} from "@/lib/home/summary";

function makeProject(overrides: Partial<ProjectListItem> = {}): ProjectListItem {
  return {
    id: "project-1",
    title: "Proposal Uji",
    scheme_code: "PDP-2026",
    scheme_name: "Penelitian Dosen Pemula 2026",
    institution: "Universitas Contoh",
    status: "needs_revision",
    deadline_at: "2026-12-25T16:59:00Z",
    deadline_label: "25 Des 2026, 23.59 WIB",
    days_remaining_wib: 12,
    penggugur_open: 3,
    catatan_open: 5,
    readiness_score: 15,
    latest_run_id: "run-1",
    created_at: "2026-12-10T08:00:00Z",
    ...overrides,
  };
}

test("ringkasan memilih tenggat terdekat dan menjumlahkan penggugur", () => {
  const summary = summarizeProjects([
    makeProject({ retracted_count: 1 }),
    makeProject({
      id: "project-2",
      deadline_label: "06 Jan 2027, 23.59 WIB",
      days_remaining_wib: 24,
      penggugur_open: 0,
    }),
    makeProject({
      id: "project-3",
      status: "submitted",
      days_remaining_wib: -3,
      penggugur_open: 9,
    }),
  ]);

  assert.equal(summary.nearestDeadline?.id, "project-1");
  assert.equal(summary.openPenggugur, 3);
  assert.equal(summary.projectsWithPenggugur, 1);
  assert.equal(summary.retractedArticles, 1);
});

test("proyek terkirim tidak dihitung pada ringkasan terbuka", () => {
  const summary = summarizeProjects([
    makeProject({ status: "submitted", penggugur_open: 4 }),
  ]);

  assert.equal(summary.nearestDeadline, null);
  assert.equal(summary.openPenggugur, 0);
});

test("filter status dan pencarian judul atau skema", () => {
  const projects = [
    makeProject(),
    makeProject({
      id: "project-2",
      title: "Model Banjir Rob",
      scheme_name: "Penelitian Terapan 2026",
      status: "awaiting_review",
    }),
  ];

  assert.equal(filterProjects(projects, "all", "").length, 2);
  assert.equal(filterProjects(projects, "awaiting_review", "").length, 1);
  assert.equal(filterProjects(projects, "all", "banjir").length, 1);
  assert.equal(filterProjects(projects, "all", "terapan").length, 1);
  assert.equal(filterProjects(projects, "all", "tidak ada").length, 0);
});

test("label hitung mundur dan tanggal tenggat", () => {
  assert.equal(deadlineCountdown(12), "12 hari lagi");
  assert.equal(deadlineCountdown(0), "Hari ini");
  assert.equal(deadlineCountdown(-3), "Lewat 3 hari");
  assert.equal(deadlineDate("25 Des 2026, 23.59 WIB"), "25 Des 2026");
});

test("label aksi mengikuti status proyek", () => {
  assert.equal(actionLabel("needs_revision"), "Periksa");
  assert.equal(actionLabel("awaiting_review"), "Minta Persetujuan");
  assert.equal(actionLabel("submitted"), "Lihat Riwayat");
});

test("tombol lihat riwayat menuju ke layar riwayat", () => {
  assert.equal(
    projectActionHref("project-1", "submitted"),
    "/projects/project-1/riwayat",
  );
  assert.equal(
    projectActionHref("project-1", "archived"),
    "/projects/project-1/riwayat",
  );
  assert.equal(
    projectActionHref("project-1", "awaiting_review"),
    "/projects/project-1/persetujuan",
  );
  assert.equal(
    projectActionHref("project-1", "needs_revision"),
    "/projects/project-1/ruang-kerja",
  );
});

test("label skema membuang tahun di ujung", () => {
  assert.equal(
    schemeLabel("Penelitian Dosen Pemula 2026"),
    "Penelitian Dosen Pemula",
  );
  assert.equal(
    schemeLabel("Penelitian Terapan (2026)"),
    "Penelitian Terapan",
  );
  assert.equal(schemeLabel("Penelitian Dasar"), "Penelitian Dasar");
});

test("varian aksi mengikuti status proyek", () => {
  assert.equal(actionVariant("needs_revision"), "primary");
  assert.equal(actionVariant("awaiting_review"), "outline");
  assert.equal(actionVariant("submitted"), "outline");
});
