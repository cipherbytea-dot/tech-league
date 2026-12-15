import assert from "node:assert/strict";
import test from "node:test";

import type { RunEvent } from "@/lib/api/types";

import { measurementSummaryFromEvents } from "./measurements";

function measurementEvent(
  seq: number,
  data: Record<string, unknown>,
): RunEvent {
  return {
    created_at: `2026-12-12T13:00:0${seq}Z`,
    message: "Format terukur.",
    payload: { data },
    seq,
    tool_name: "measure_format",
    type: "tool_result",
  };
}

const DOCX_DATA = {
  confidence_by_aspect: {
    margins: "pasti",
    page_numbers: "perkiraan",
    spacing: "pasti",
    typography: "pasti",
  },
  format: "docx",
  overall_confidence: "pasti",
  page_count: 25,
  page_numbers: { format: "arabic", position: "bottom_center", present: true },
  sections: [
    {
      index: 0,
      margins_cm: { bottom: 2.54, left: 2.54, right: 2.54, top: 2.54 },
      orientation: "portrait",
    },
  ],
  spacing: [{ after_pt: 0, before_pt: 0, line_spacing: 1.5, section_index: 0 }],
  typography: { default_font: "Times New Roman", default_size_pt: 12 },
  warnings: [],
};

test("measurementSummaryFromEvents_meringkas_docx_pasti", () => {
  const summary = measurementSummaryFromEvents([measurementEvent(1, DOCX_DATA)]);
  assert.equal(summary.available, true);
  assert.equal(summary.title, "Ringkasan Ukuran Berkas (Word · Pasti)");
  assert.equal(summary.pagesLabel, "25 halaman");
  assert.deepEqual(
    summary.cards.map((card) => [card.label, card.value, card.detail, card.tone]),
    [
      ["Margin", "2,54 cm", "Terukur", "success"],
      ["Huruf", "Times New Roman 12pt", "Terukur", "success"],
      ["Spasi", "1,5", "Terukur", "success"],
      ["Halaman", "25 halaman", "Nomor halaman terdeteksi", "success"],
    ],
  );
});

test("measurementSummaryFromEvents_memakai_hasil_terakhir", () => {
  const summary = measurementSummaryFromEvents([
    measurementEvent(1, { ...DOCX_DATA, page_count: 18 }),
    measurementEvent(2, { ...DOCX_DATA, page_count: 19 }),
  ]);
  assert.equal(summary.pagesLabel, "19 halaman");
});

test("measurementSummaryFromEvents_menandai_pdf_sebagai_perkiraan", () => {
  const summary = measurementSummaryFromEvents([
    measurementEvent(1, {
      ...DOCX_DATA,
      format: "pdf",
      overall_confidence: "perkiraan",
    }),
  ]);
  assert.equal(summary.title, "Ringkasan Ukuran Berkas (PDF · Perkiraan)");
});

test("measurementSummaryFromEvents_menangani_margin_berbeda_per_sisi", () => {
  const summary = measurementSummaryFromEvents([
    measurementEvent(1, {
      ...DOCX_DATA,
      sections: [
        {
          index: 0,
          margins_cm: { bottom: 2, left: 2, right: 2, top: 3 },
        },
      ],
    }),
  ]);
  assert.equal(summary.cards[0]?.value, "3-2-2-2 cm");
});

test("measurementSummaryFromEvents_menandai_spasi_sebagian_tidak_terbaca", () => {
  const summary = measurementSummaryFromEvents([
    measurementEvent(1, {
      ...DOCX_DATA,
      spacing: [
        { line_spacing: 1.5, section_index: 0 },
        { line_spacing: null, section_index: 1 },
      ],
    }),
  ]);
  const spacing = summary.cards.find((card) => card.key === "spacing");
  assert.equal(spacing?.value, "Tidak tersedia");
  assert.equal(spacing?.tone, "warning");
});

test("measurementSummaryFromEvents_memberi_pesan_bila_belum_ada_data", () => {
  const summary = measurementSummaryFromEvents([]);
  assert.equal(summary.available, false);
  assert.deepEqual(summary.cards, []);
  assert.equal(summary.note, "Ringkasan ukuran belum tersedia pada data pemeriksaan ini.");
});

test("measurementSummaryFromEvents_mengabaikan_tool_lain", () => {
  const event: RunEvent = {
    created_at: "2026-12-12T13:00:00Z",
    message: "Lain.",
    payload: { data: DOCX_DATA },
    seq: 1,
    tool_name: "check_numbers",
    type: "tool_result",
  };
  assert.equal(measurementSummaryFromEvents([event]).available, false);
});
