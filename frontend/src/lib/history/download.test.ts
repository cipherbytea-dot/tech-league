import assert from "node:assert/strict";
import test from "node:test";

import { demoHistoryData } from "./demo";
import {
  appendixFilename,
  buildDemoFinalText,
  demoFinalFilename,
  triggerBlobDownload,
} from "./download";

test("appendixFilename_menyaring_id_proyek_dan_menjaga_ekstensi", () => {
  assert.equal(
    appendixFilename("demo-pdp-2026"),
    "Lampiran_Riwayat_Audit_DEMO-PDP-2026.pdf",
  );
  assert.equal(appendixFilename("../../"), "Lampiran_Riwayat_Audit_PROYEK.pdf");
});

test("demoFinalFilename_dan_buildDemoFinalText_jujur_soal_mode_demo", () => {
  assert.equal(demoFinalFilename("v3"), "Proposal_Demo_v3_Final.demo.txt");
  const text = buildDemoFinalText(demoHistoryData("terkirim"));
  assert.match(text, /MODE DEMO/);
  assert.match(text, /bukan naskah proposal asli/);
  assert.match(text, /bukan keputusan resmi/);
  assert.match(text, /Judul: Deteksi Dini Kualitas Air Tambak/);
});

test("triggerBlobDownload_tidak_menyentuh_dom_saat_dijalankan_di_node", () => {
  assert.doesNotThrow(() =>
    triggerBlobDownload(new Blob(["halo"], { type: "text/plain" }), "a.txt"),
  );
});
