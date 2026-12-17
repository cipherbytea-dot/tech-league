import assert from "node:assert/strict";
import test from "node:test";

import {
  formatWibDate,
  formatWibShortClock,
  humanizeCode,
  joinVersionLabels,
  retentionFrom,
  versionNumber,
} from "./format";

test("formatWibDate_dan_jam_mengikuti_zona_wib", () => {
  assert.equal(formatWibDate("2026-12-11T19:45:00Z"), "12 Des 2026");
  assert.equal(formatWibDate("2026-12-10T07:05:00Z"), "10 Des 2026");
  assert.equal(formatWibShortClock("2026-12-11T19:45:00Z"), "02.45 WIB");
  assert.equal(formatWibDate(null), "—");
  assert.equal(formatWibShortClock("bukan-tanggal"), "—");
});

test("retentionFrom_menghitung_hari_tersisa_dan_jendela_simpan", () => {
  const view = retentionFrom(
    "2026-12-19T12:40:00Z",
    "2026-12-12T12:40:00Z",
    "2026-12-13T03:00:00Z",
  );
  assert.equal(view.daysLeft, 6);
  assert.equal(view.windowDays, 7);
  assert.equal(view.label, "6 hari tersisa");
  assert.equal(view.savedLabel, "Disimpan 7 hari");
  assert.equal(view.detail, "Dihapus otomatis pada 19 Des 2026");
});

test("retentionFrom_menandai_masa_simpan_berakhir_dan_data_kosong", () => {
  const expired = retentionFrom(
    "2026-12-19T12:40:00Z",
    "2026-12-12T12:40:00Z",
    "2026-12-21T00:00:00Z",
  );
  assert.equal(expired.daysLeft, 0);
  assert.equal(expired.label, "Masa simpan telah berakhir");
  const missing = retentionFrom(null, null, "2026-12-13T00:00:00Z");
  assert.equal(missing.daysLeft, null);
  assert.equal(missing.label, "Masa simpan belum tercatat");
});

test("versionNumber_dan_joinVersionLabels_menangani_masukan_tidak_valid", () => {
  assert.equal(versionNumber("v3"), 3);
  assert.equal(versionNumber("V12"), 12);
  assert.equal(versionNumber("draf"), 0);
  assert.equal(versionNumber(null), 0);
  assert.equal(joinVersionLabels([]), "belum ada versi");
  assert.equal(joinVersionLabels(["v1"]), "v1");
  assert.equal(joinVersionLabels(["v1", "v2"]), "v1 dan v2");
  assert.equal(joinVersionLabels(["v1", "v2", "v3"]), "v1, v2, dan v3");
});

test("humanizeCode_mengubah_kode_snake_case_menjadi_kata", () => {
  assert.equal(humanizeCode("MARGIN_KIRI_MIN"), "Margin kiri min");
  assert.equal(humanizeCode(""), "temuan");
});
