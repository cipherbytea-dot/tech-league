import assert from "node:assert/strict";
import test from "node:test";

import {
  nextWorkspaceTab,
  workspacePanelId,
  workspaceTabId,
} from "./tabs";

test("navigasi_papan_tik_tab_melingkar_dua_arah", () => {
  assert.equal(nextWorkspaceTab("temuan", "ArrowRight"), "pustaka");
  assert.equal(nextWorkspaceTab("pustaka", "ArrowRight"), "temuan");
  assert.equal(nextWorkspaceTab("temuan", "ArrowLeft"), "pustaka");
  assert.equal(nextWorkspaceTab("pustaka", "ArrowLeft"), "temuan");
});

test("navigasi_papan_tik_tab_mendukung_home_dan_end", () => {
  assert.equal(nextWorkspaceTab("pustaka", "Home"), "temuan");
  assert.equal(nextWorkspaceTab("temuan", "End"), "pustaka");
});

test("navigasi_papan_tik_mengabaikan_tombol_lain", () => {
  assert.equal(nextWorkspaceTab("temuan", "Enter"), null);
  assert.equal(nextWorkspaceTab("temuan", "Tab"), null);
});

test("id_tab_dan_panel_terhubung_dengan_nama_stabil", () => {
  assert.equal(workspaceTabId("temuan"), "workspace-tab-temuan");
  assert.equal(workspacePanelId("pustaka"), "workspace-tabpanel-pustaka");
});
