import assert from "node:assert/strict";
import test from "node:test";

import type { RevisionChange, RevisionDiff } from "@/lib/api/types";

import {
  confidenceLabel,
  confidenceTone,
  formatCount,
  locatorLabel,
  revisionChangeView,
  revisionDiffSummaryText,
  revisionRangeLabel,
} from "./diff";

const CHANGE: RevisionChange = {
  after: "3,00 cm",
  before: "4,00 cm",
  confidence: "pasti",
  element: "margin_kiri",
  finding_id: "f-1",
  locator: { section: 0 },
};

test("revisionChangeView_memetakan_nilai_dan_judul_unsur", () => {
  const view = revisionChangeView(CHANGE, 0);
  assert.equal(view.title, "Margin kiri");
  assert.equal(view.before, "4,00 cm");
  assert.equal(view.after, "3,00 cm");
  assert.equal(view.location, "Bagian 1");
  assert.equal(view.confidenceLabel, "Keyakinan pasti");
});

test("locatorLabel_mengembalikan_string_kosong_tanpa_bagian", () => {
  assert.equal(locatorLabel(null), "");
  assert.equal(locatorLabel({ paragraph: 2 }), "");
  assert.equal(locatorLabel({ section: 1 }), "Bagian 2");
});

test("confidenceLabel_dan_tone_mengikuti_tiga_nilai_kontrak", () => {
  assert.equal(confidenceLabel("perkiraan"), "Keyakinan perkiraan");
  assert.equal(confidenceLabel("model"), "Perkiraan model");
  assert.equal(confidenceTone("pasti"), "success");
  assert.equal(confidenceTone("perkiraan"), "warning");
  assert.equal(confidenceTone("model"), "neutral");
});

test("revisionDiffSummaryText_memakai_format_angka_indonesia", () => {
  assert.equal(
    revisionDiffSummaryText({ changed: 6, skipped: 1, warnings: 2 }),
    "6 perubahan · 1 dilewati · 2 peringatan",
  );
  assert.equal(formatCount(12345), "12.345");
});

test("revisionRangeLabel_menampilkan_versi_dasar_dan_keluaran", () => {
  const diff = {
    base: { document_id: "a", filename: "proposal_v1.docx", version_label: "v1" },
    changes: [],
    output: { document_id: "b", filename: "proposal_v2.docx", version_label: "v2" },
    revision_id: "r-1",
    summary: { changed: 0, skipped: 0, warnings: 0 },
  } satisfies RevisionDiff;
  assert.equal(revisionRangeLabel(diff), "v1 → v2");
});
