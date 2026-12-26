import assert from "node:assert/strict";
import test from "node:test";

import type { ProjectListItem } from "@/lib/api/types";

import {
  awaitingApprovalCount,
  latestProject,
  projectOptionLabel,
  projectSectionHref,
  sortProjectsByUpdated,
} from "./select";

function project(
  id: string,
  overrides: Partial<ProjectListItem> = {},
): ProjectListItem {
  return {
    id,
    awaiting_approval: false,
    catatan_open: 0,
    created_at: "2026-12-01T00:00:00Z",
    deadline_at: null,
    deadline_label: null,
    days_remaining_wib: null,
    institution: "Universitas Contoh",
    latest_run_id: null,
    penggugur_open: 0,
    proposal_type: "penelitian",
    readiness_score: null,
    scheme_code: "",
    scheme_name: "",
    status: "draft",
    title: `Proyek ${id}`,
    updated_at: "2026-12-01T00:00:00Z",
    ...overrides,
  };
}

test("pemilih_proyek_mengurutkan_updated_at_dan_memilih_terbaru", () => {
  const older = project("lama", { updated_at: "2026-12-10T00:00:00Z" });
  const newer = project("baru", { updated_at: "2026-12-12T00:00:00Z" });
  assert.deepEqual(
    sortProjectsByUpdated([older, newer]).map((item) => item.id),
    ["baru", "lama"],
  );
  assert.equal(latestProject([older, newer])?.id, "baru");
  assert.equal(latestProject([]), null);
});

test("badge_menghitung_proyek_yang_menunggu_persetujuan_warisan", () => {
  const projects = [
    project("a", { awaiting_approval: true }),
    project("b"),
    project("c", { awaiting_approval: true }),
  ];
  assert.equal(awaitingApprovalCount(projects), 2);
  assert.equal(awaitingApprovalCount([project("b")]), 0);
  assert.equal(
    projectOptionLabel(projects[0]!),
    "Proyek a — menunggu persetujuan",
  );
});

test("tautan_pemilih_mengarah_ke_layar_proyek", () => {
  assert.equal(
    projectSectionHref("proyek-1", "persetujuan"),
    "/projects/proyek-1/persetujuan",
  );
  assert.equal(
    projectSectionHref("proyek-1", "riwayat"),
    "/projects/proyek-1/riwayat",
  );
});
