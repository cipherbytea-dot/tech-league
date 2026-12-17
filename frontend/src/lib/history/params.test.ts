import assert from "node:assert/strict";
import test from "node:test";

import { parseHistoryParams } from "./params";

test("parseHistoryParams_memberi_bawaan_utama_terkirim", () => {
  assert.deepEqual(parseHistoryParams({}), {
    compareKey: null,
    deleteModal: false,
    scenario: "terkirim",
    view: "utama",
  });
});

test("parseHistoryParams_membaca_skenario_dan_pasangan_versi", () => {
  const parsed = parseHistoryParams({
    bandingkan: "v2-v3",
    skenario: "draf",
  });
  assert.equal(parsed.scenario, "draf");
  assert.equal(parsed.view, "bandingkan");
  assert.equal(parsed.compareKey, "v2-v3");
});

test("parseHistoryParams_menolak_pasangan_versi_terbalik_atau_rusak", () => {
  assert.equal(parseHistoryParams({ bandingkan: "v3-v2" }).compareKey, null);
  assert.equal(parseHistoryParams({ bandingkan: "v2" }).compareKey, null);
  assert.equal(parseHistoryParams({ bandingkan: "v2-v2" }).compareKey, null);
});

test("parseHistoryParams_membaca_lampiran_dan_modal_hapus", () => {
  const appendix = parseHistoryParams({ lampiran: "1" });
  assert.equal(appendix.view, "lampiran");
  const deleteModal = parseHistoryParams({ hapus: "true" });
  assert.equal(deleteModal.deleteModal, true);
  const viewParam = parseHistoryParams({ tampilan: "bandingkan" });
  assert.equal(viewParam.view, "bandingkan");
  assert.equal(viewParam.compareKey, null);
});

test("parseHistoryParams_mengambil_nilai_pertama_dan_mengabaikan_tak_dikenal", () => {
  const parsed = parseHistoryParams({
    bandingkan: ["v1-v2", "v2-v3"],
    skenario: ["kosong", "terkirim"],
  });
  assert.equal(parsed.scenario, "kosong");
  assert.equal(parsed.compareKey, "v1-v2");
  const unknown = parseHistoryParams({ skenario: "acak", bandingkan: [] });
  assert.equal(unknown.scenario, "terkirim");
  assert.equal(unknown.view, "utama");
});
