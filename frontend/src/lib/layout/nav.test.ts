import assert from "node:assert/strict";
import test from "node:test";

import {
  EMPTY_APPROVALS_HREF,
  EMPTY_HISTORY_HREF,
  EMPTY_WORKSPACE_HREF,
  projectNavHref,
  sidebarProjectId,
} from "@/lib/layout/nav";

test("sidebarProjectId_memakai_proyek_dari_route", () => {
  assert.equal(sidebarProjectId("proyek-1", null), "proyek-1");
});

test("sidebarProjectId_mengabaikan_route_buat_proyek", () => {
  assert.equal(sidebarProjectId("new", null), null);
  assert.equal(sidebarProjectId("new", "proyek-1"), "proyek-1");
});

test("sidebarProjectId_jatuh_ke_proyek_terakhir", () => {
  assert.equal(sidebarProjectId(null, "proyek-1"), "proyek-1");
});

test("sidebarProjectId_mengembalikan_null_tanpa_proyek", () => {
  assert.equal(sidebarProjectId(null, null), null);
});

test("projectNavHref_membangun_rute_proyek", () => {
  assert.equal(
    projectNavHref("proyek-1", "ruang-kerja"),
    "/projects/proyek-1/ruang-kerja",
  );
  assert.equal(
    projectNavHref("proyek-1", "persetujuan"),
    "/projects/proyek-1/persetujuan",
  );
  assert.equal(
    projectNavHref("proyek-1", "riwayat"),
    "/projects/proyek-1/riwayat",
  );
});

test("projectNavHref_kembali_ke_empty_state_tanpa_proyek", () => {
  assert.equal(projectNavHref(null, "ruang-kerja"), EMPTY_WORKSPACE_HREF);
  assert.equal(projectNavHref(null, "persetujuan"), EMPTY_APPROVALS_HREF);
  assert.equal(projectNavHref(null, "riwayat"), EMPTY_HISTORY_HREF);
  assert.equal(EMPTY_WORKSPACE_HREF, "/ruang-kerja");
  assert.equal(EMPTY_APPROVALS_HREF, "/persetujuan");
  assert.equal(EMPTY_HISTORY_HREF, "/riwayat");
});
