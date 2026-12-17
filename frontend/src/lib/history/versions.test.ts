import assert from "node:assert/strict";
import test from "node:test";

import type { HistoryVersion, VersionChange } from "./model";
import {
  compareOptionsFor,
  comparisonFromMissingCodes,
  parseCompareKey,
  resolveComparison,
} from "./versions";

function version(
  label: string,
  overrides: Partial<HistoryVersion> = {},
): HistoryVersion {
  return {
    compareKey: null,
    createdAt: "2026-12-10T00:00:00Z",
    dateLabel: "10 Des 2026, 07.00 WIB",
    documentId: null,
    filename: null,
    findingCodes: [],
    fixedCodes: [],
    footerMeta: null,
    formatLabel: "Word · Pasti",
    id: `id-${label}`,
    isFinal: false,
    statusLabel: "Pasti",
    statusTone: "neutral",
    summary: "Ringkasan",
    title: `Judul ${label}`,
    version: label,
    ...overrides,
  };
}

test("parseCompareKey_menerima_pasangan_naik_dan_menolak_lainnya", () => {
  assert.deepEqual(parseCompareKey("v2-v3"), { base: "v2", output: "v3" });
  assert.equal(parseCompareKey("v3-v2"), null);
  assert.equal(parseCompareKey("v1-v1"), null);
  assert.equal(parseCompareKey(null), null);
  assert.equal(parseCompareKey("acak"), null);
});

test("compareOptionsFor_mengurutkan_pasangan_bersebelahan_terbaru_dulu", () => {
  const options = compareOptionsFor([
    version("v2"),
    version("v1"),
    version("v3"),
  ]);
  assert.deepEqual(options, [
    { key: "v2-v3", label: "v2 → v3" },
    { key: "v1-v2", label: "v1 → v2" },
  ]);
  assert.deepEqual(compareOptionsFor([version("v1")]), []);
});

test("resolveComparison_memakai_kunci_diminta_atau_jatuh_ke_pasangan_terbaru", () => {
  const change: VersionChange = {
    afterLabel: "Baru (v3)",
    afterText: "Baru",
    beforeLabel: "Lama (v2)",
    beforeText: "Lama",
    id: "c1",
    meta: "Meta",
    statusLabel: "Selesai",
    statusTone: "success",
    title: "Judul",
  };
  const comparisons = {
    "v2-v3": {
      available: true,
      baseDateLabel: "x",
      baseTitle: "v2",
      baseVersion: "v2",
      changes: [change],
      key: "v2-v3",
      notice: null,
      outputDateLabel: "y",
      outputTitle: "v3",
      outputVersion: "v3",
      summaryLabel: "1 perubahan",
    },
  };
  const versions = [version("v1"), version("v2"), version("v3")];
  assert.equal(resolveComparison(comparisons, "v2-v3", versions)?.key, "v2-v3");
  assert.equal(resolveComparison(comparisons, "v1-v2", versions)?.key, "v2-v3");
  assert.equal(resolveComparison({}, "v2-v3", versions), null);
});

test("comparisonFromMissingCodes_menurunkan_perubahan_dari_kode_hilang", () => {
  const base = version("v2", {
    findingCodes: ["ANGGARAN_MELEBIHI_BATAS", "SPASI_BARIS"],
  });
  const output = version("v3", {
    fixedCodes: ["ANGGARAN_MELEBIHI_BATAS", "SPASI_BARIS"],
  });
  const comparison = comparisonFromMissingCodes(base, output);
  assert.equal(comparison.available, true);
  assert.equal(comparison.key, "v2-v3");
  assert.equal(comparison.changes.length, 2);
  assert.ok(comparison.changes[0]?.title.includes("Batas anggaran"));
  assert.match(comparison.notice ?? "", /Rincian diff lengkap belum tersedia/);
  const empty = comparisonFromMissingCodes(base, version("v3"));
  assert.equal(empty.available, false);
  assert.equal(empty.changes.length, 0);
});
