import assert from "node:assert/strict";
import test from "node:test";

import type { ProjectListItem } from "@/lib/api/types";
import { DEMO_SCHEME_NAMES } from "@/lib/demoSchemes";
import {
  actionLabel,
  actionVariant,
  filterProjects,
  projectActionHref,
  schemeDisplayName,
  summarizeProjects,
} from "@/lib/home/summary";

function makeProject(overrides: Partial<ProjectListItem> = {}): ProjectListItem {
  return {
    id: "project-1",
    title: "Proposal Uji",
    scheme_code: "PDP-2026",
    scheme_name: DEMO_SCHEME_NAMES["PDP-2026"],
    institution: "Universitas Contoh",
    proposal_type: "penelitian",
    status: "needs_revision",
    deadline_at: "2026-12-25T16:59:00Z",
    deadline_label: "25 Des 2026, 23.59 WIB",
    days_remaining_wib: 12,
    penggugur_open: 3,
    catatan_open: 5,
    readiness_score: 15,
    latest_run_id: "run-1",
    created_at: "2026-12-10T08:00:00Z",
    updated_at: "2026-12-10T08:00:00Z",
    awaiting_approval: false,
    ...overrides,
  };
}

test("ringkasan menjumlahkan penggugur dan peringatan referensi", () => {
  const summary = summarizeProjects([
    makeProject({ retracted_count: 1 }),
    makeProject({
      id: "project-2",
      penggugur_open: 0,
    }),
    makeProject({
      id: "project-3",
      status: "submitted",
      penggugur_open: 9,
    }),
  ]);

  assert.equal(summary.openPenggugur, 3);
  assert.equal(summary.projectsWithPenggugur, 1);
  assert.equal(summary.retractedArticles, 1);
});

test("proyek terkirim tidak dihitung pada ringkasan terbuka", () => {
  const summary = summarizeProjects([
    makeProject({ status: "submitted", penggugur_open: 4 }),
  ]);

  assert.equal(summary.openPenggugur, 0);
});

test("proyek tanpa tenggat tetap dihitung pada ringkasan terbuka", () => {
  const summary = summarizeProjects([
    makeProject({
      deadline_at: null,
      deadline_label: null,
      days_remaining_wib: null,
      penggugur_open: 2,
    }),
  ]);

  assert.equal(summary.openPenggugur, 2);
  assert.equal(summary.projectsWithPenggugur, 1);
});

test("filter status dan pencarian judul atau skema", () => {
  const projects = [
    makeProject(),
    makeProject({
      id: "project-2",
      title: "Model Banjir Rob",
      scheme_name: DEMO_SCHEME_NAMES["PT-2026"],
      status: "submitted",
    }),
  ];

  assert.equal(filterProjects(projects, "all", "").length, 2);
  assert.equal(filterProjects(projects, "submitted", "").length, 1);
  assert.equal(filterProjects(projects, "all", "banjir").length, 1);
  assert.equal(filterProjects(projects, "all", "terapan").length, 1);
  assert.equal(filterProjects(projects, "all", "tidak ada").length, 0);
});

test("nama skema kosong memakai label jenis proposal sebagai fallback", () => {
  assert.equal(
    schemeDisplayName(
      makeProject({ scheme_name: "", proposal_type: "penelitian" }),
    ),
    "Penelitian",
  );
  assert.equal(
    schemeDisplayName(
      makeProject({ scheme_name: "  ", proposal_type: "pengabdian" }),
    ),
    "Pengabdian Masyarakat",
  );
  assert.equal(
    schemeDisplayName(
      makeProject({
        scheme_name: DEMO_SCHEME_NAMES["PT-2026"],
        proposal_type: "penelitian",
      }),
    ),
    DEMO_SCHEME_NAMES["PT-2026"],
  );
});

test("label aksi mengikuti status proyek", () => {
  assert.equal(actionLabel("needs_revision"), "Periksa");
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
    projectActionHref("project-1", "needs_revision"),
    "/projects/project-1/ruang-kerja",
  );
});

test("varian aksi mengikuti status proyek", () => {
  assert.equal(actionVariant("needs_revision"), "primary");
  assert.equal(actionVariant("submitted"), "outline");
});
