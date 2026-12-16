import assert from "node:assert/strict";
import test from "node:test";

import {
  formatFileSize,
  formatWibDateTime,
  nextVersionOf,
  normalizeDraftVersion,
  shortWibClock,
  versionChipText,
  versionFormatLabel,
} from "./format";

test("formatWibDateTime_mengonversi_utc_ke_wib_dengan_nama_bulan_indonesia", () => {
  assert.equal(
    formatWibDateTime("2026-12-11T12:22:00Z"),
    "11 Des 2026, 19.22 WIB",
  );
  assert.equal(
    formatWibDateTime("2026-12-31T17:30:00Z"),
    "1 Jan 2027, 00.30 WIB",
  );
  assert.equal(formatWibDateTime(null), "—");
  assert.equal(formatWibDateTime("bukan-tanggal"), "—");
});

test("shortWibClock_mengambil_jam_dari_label_lengkap", () => {
  assert.equal(shortWibClock("11 Des 2026, 19.22 WIB"), "19.22 WIB");
  assert.equal(shortWibClock("19.22 WIB"), "19.22 WIB");
  assert.equal(shortWibClock(null), null);
  assert.equal(shortWibClock("11 Des 2026"), null);
});

test("formatFileSize_membulatkan_satuan_berkas", () => {
  assert.equal(formatFileSize(0), "0 B");
  assert.equal(formatFileSize(512), "512 B");
  assert.equal(formatFileSize(1536), "2 KB");
  assert.equal(formatFileSize(253952), "248 KB");
  assert.equal(formatFileSize(5 * 1024 * 1024), "5.0 MB");
});

test("normalizeDraftVersion_dan_nextVersionOf_menaikkan_versi", () => {
  assert.equal(normalizeDraftVersion("v2"), "v2");
  assert.equal(normalizeDraftVersion("V7"), "v7");
  assert.equal(normalizeDraftVersion(null), "v1");
  assert.equal(normalizeDraftVersion("draf"), "v1");
  assert.equal(nextVersionOf("v2"), "v3");
  assert.equal(nextVersionOf(null), "v2");
});

test("versionChipText_membedakan_docx_pasti_dan_pdf_perkiraan", () => {
  assert.equal(versionFormatLabel("docx"), "Word (ukuran pasti)");
  assert.equal(versionFormatLabel("pdf"), "PDF (perkiraan)");
  assert.equal(versionFormatLabel(null), "Format belum terdeteksi");
  assert.equal(
    versionChipText("v2", "v3", "docx"),
    "v2 → v3 · Word (ukuran pasti)",
  );
});
