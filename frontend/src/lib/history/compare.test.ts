import assert from "node:assert/strict";
import test from "node:test";

import type { RevisionDiff } from "@/lib/api/types";

import { comparisonFromDiff, elementTitle } from "./compare";

const DIFF: RevisionDiff = {
  base: {
    document_id: "doc-v2",
    filename: "Draf_v2.docx",
    version_label: "v2",
  },
  changes: [
    {
      after: "1.50",
      before: "1.15",
      confidence: "pasti",
      element: "spasi_baris",
      finding_id: "f-1",
      locator: null,
    },
    {
      after: null,
      before: "2,54 cm",
      confidence: "perkiraan",
      element: "margin_kiri",
      finding_id: "f-2",
      locator: null,
    },
  ],
  output: {
    document_id: "doc-v3",
    filename: "Draf_v3.docx",
    version_label: "v3",
  },
  revision_id: "rev-1",
  summary: { changed: 1, skipped: 1, warnings: 0 },
};

test("comparisonFromDiff_memeta_perubahan_server_ke_kartu_perbandingan", () => {
  const comparison = comparisonFromDiff(DIFF);
  assert.equal(comparison.available, true);
  assert.equal(comparison.key, "v2-v3");
  assert.equal(comparison.baseTitle, "Draf_v2.docx");
  assert.equal(comparison.outputTitle, "Draf_v3.docx");
  assert.equal(comparison.changes.length, 2);
  assert.equal(comparison.summaryLabel, "2 perubahan tercatat");
  const first = comparison.changes[0];
  assert.equal(first?.title, "Penyesuaian Spasi Baris Badan Teks");
  assert.equal(first?.afterText, "1.50");
  assert.equal(first?.statusTone, "success");
  assert.match(first?.meta ?? "", /Keyakinan Pasti/);
  const second = comparison.changes[1];
  assert.equal(second?.title, "Penyesuaian Margin Kiri");
  assert.equal(second?.statusLabel, "Tidak berubah");
  assert.equal(second?.statusTone, "neutral");
});

test("comparisonFromDiff_menangani_daftar_kosong_dan_judul_tak_dikenal", () => {
  const empty = comparisonFromDiff({ ...DIFF, changes: [] });
  assert.equal(empty.summaryLabel, "Tidak ada perubahan tercatat");
  assert.equal(elementTitle("judul_baru"), "Perubahan Judul baru");
  assert.equal(elementTitle("font_size"), "Penyesuaian Ukuran Huruf Naskah");
});
