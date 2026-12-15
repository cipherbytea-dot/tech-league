import assert from "node:assert/strict";
import test from "node:test";

import {
  parseWorkspaceParams,
  parseWorkspaceScenario,
  parseWorkspaceTab,
} from "./params";

test("parseWorkspaceParams_memberi_bawaan_temuan_normal", () => {
  assert.deepEqual(parseWorkspaceParams({}), {
    scenario: "normal",
    tab: "temuan",
  });
});

test("parseWorkspaceParams_membaca_tab_pustaka_dan_skenario_offline", () => {
  assert.deepEqual(
    parseWorkspaceParams({ skenario: "offline", tab: "pustaka" }),
    { scenario: "offline", tab: "pustaka" },
  );
});

test("parseWorkspaceParams_menerima_demo_offline_sebagai_alias", () => {
  assert.deepEqual(parseWorkspaceParams({ demo: "offline" }), {
    scenario: "offline",
    tab: "temuan",
  });
});

test("parseWorkspaceParams_mengabaikan_nilai_tak_dikenal", () => {
  assert.deepEqual(parseWorkspaceParams({ demo: "lain", tab: "acak" }), {
    scenario: "normal",
    tab: "temuan",
  });
});

test("parseWorkspaceParams_mengambil_nilai_pertama_dari_array", () => {
  assert.deepEqual(
    parseWorkspaceParams({ skenario: ["offline", "normal"], tab: ["pustaka"] }),
    { scenario: "offline", tab: "pustaka" },
  );
});

test("parseWorkspaceTab_dan_scenario_menolak_nilai_kosong", () => {
  assert.equal(parseWorkspaceTab(undefined), "temuan");
  assert.equal(parseWorkspaceTab(""), "temuan");
  assert.equal(parseWorkspaceScenario(undefined), "normal");
  assert.equal(parseWorkspaceScenario("offline"), "offline");
});
