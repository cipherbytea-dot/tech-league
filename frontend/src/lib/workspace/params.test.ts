import assert from "node:assert/strict";
import test from "node:test";

import {
  parseWorkspaceParams,
  parseWorkspaceScenario,
  parseWorkspaceTab,
  parseWorkspaceView,
} from "./params";

test("parseWorkspaceParams_memberi_bawaan_temuan_normal", () => {
  assert.deepEqual(parseWorkspaceParams({}), {
    scenario: "normal",
    tab: "temuan",
    view: "percakapan",
  });
});

test("parseWorkspaceParams_membaca_tab_pustaka_dan_skenario_offline", () => {
  assert.deepEqual(
    parseWorkspaceParams({ skenario: "offline", tab: "pustaka" }),
    { scenario: "offline", tab: "pustaka", view: "percakapan" },
  );
});

test("parseWorkspaceParams_membaca_tampilan_hasil", () => {
  assert.deepEqual(parseWorkspaceParams({ tampilan: "hasil" }), {
    scenario: "normal",
    tab: "temuan",
    view: "hasil",
  });
});

test("parseWorkspaceParams_menerima_demo_offline_sebagai_alias", () => {
  assert.deepEqual(parseWorkspaceParams({ demo: "offline" }), {
    scenario: "offline",
    tab: "temuan",
    view: "percakapan",
  });
});

test("parseWorkspaceParams_mengabaikan_nilai_tak_dikenal", () => {
  assert.deepEqual(
    parseWorkspaceParams({ demo: "lain", tab: "acak", tampilan: "lain" }),
    { scenario: "normal", tab: "temuan", view: "percakapan" },
  );
});

test("parseWorkspaceParams_mengambil_nilai_pertama_dari_array", () => {
  assert.deepEqual(
    parseWorkspaceParams({
      skenario: ["offline", "normal"],
      tab: ["pustaka"],
      tampilan: ["hasil", "percakapan"],
    }),
    { scenario: "offline", tab: "pustaka", view: "hasil" },
  );
});

test("parseWorkspaceTab_dan_scenario_menolak_nilai_kosong", () => {
  assert.equal(parseWorkspaceTab(undefined), "temuan");
  assert.equal(parseWorkspaceTab(""), "temuan");
  assert.equal(parseWorkspaceScenario(undefined), "normal");
  assert.equal(parseWorkspaceScenario("offline"), "offline");
  assert.equal(parseWorkspaceView(undefined), "percakapan");
  assert.equal(parseWorkspaceView(""), "percakapan");
  assert.equal(parseWorkspaceView("hasil"), "hasil");
});
