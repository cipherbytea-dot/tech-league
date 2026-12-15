import assert from "node:assert/strict";
import test from "node:test";

import type { MetadataMatch, Reference, VerificationAttempt } from "@/lib/api/types";

import { DEMO_REFERENCE_VIEWS } from "./demo";
import {
  buildSourceTrace,
  countsFromViews,
  orderReferenceViewsForReview,
  referenceDetailBadge,
  referenceDisplayTitle,
  referenceListBadge,
  referenceListFooter,
  referenceStatusList,
  referenceSummaryLine,
  referenceViewFromReference,
  sourceName,
  sourceTraceStateLabel,
} from "./references";

function reference(overrides: Partial<Reference> = {}): Reference {
  return {
    authors: "Santoso, B.",
    checked_at: "2026-12-12T13:00:00Z",
    doi: "10.1234/contoh.2021",
    id: "ref-1",
    journal: "Jurnal Contoh",
    metadata_match: null,
    raw_text: "Santoso, B. (2021). Contoh.",
    retraction_note: null,
    status: "verified",
    title: "Contoh Artikel",
    verified_via: "crossref",
    year: 2021,
    ...overrides,
  };
}

function attempt(overrides: Partial<VerificationAttempt> = {}): VerificationAttempt {
  return {
    created_at: "2026-12-12T13:00:00Z",
    error_code: null,
    found: true,
    http_status: 200,
    latency_ms: 240,
    query: "10.1234/contoh.2021",
    source: "crossref",
    ...overrides,
  };
}

test("referenceStatusList_membedakan_tiga_status_tanpa_vonis", () => {
  assert.equal(
    referenceStatusList(reference({ status: "problem" })),
    "Ditarik oleh penerbit di Crossref",
  );
  assert.equal(
    referenceStatusList(
      reference({
        metadata_match: {
          authors: 0.2,
          journal: 0.1,
          title: 0.3,
          year_match: false,
        },
        status: "review",
        verified_via: null,
      }),
    ),
    "Judul & penulis tidak cocok dengan data DOI",
  );
  assert.equal(
    referenceStatusList(reference({ status: "review", verified_via: null })),
    "Belum ditemukan di 3 sumber terbuka",
  );
  assert.equal(
    referenceStatusList(reference()),
    "Cocok di Crossref · DOI 10.1234/contoh.2021",
  );
});

test("referenceDisplayTitle_menyusun_penulis_tahun_judul", () => {
  assert.equal(
    referenceDisplayTitle(reference()),
    "Santoso, B. (2021) — Contoh Artikel",
  );
  assert.equal(
    referenceDisplayTitle(
      reference({ authors: null, title: null, raw_text: "Teks mentah" }),
    ),
    "Teks mentah",
  );
});

test("badge_referensi_memakai_komponen_status_yang_sama", () => {
  assert.deepEqual(referenceListBadge(reference({ status: "problem" })), {
    label: "Bermasalah",
    tone: "error",
  });
  assert.deepEqual(referenceListBadge(reference({ status: "review" })), {
    label: "Perlu Ditinjau",
    tone: "warning",
  });
  assert.deepEqual(referenceListBadge(reference()), {
    label: "Terverifikasi",
    tone: "success",
  });
  assert.deepEqual(
    referenceDetailBadge(reference({ status: "problem" })),
    { label: "Bermasalah · Ditarik Penerbit", tone: "error" },
  );
});

test("buildSourceTrace_menampilkan_rantai_crossref_hingga_doaj", () => {
  const chips = buildSourceTrace(reference({ status: "problem" }), [
    attempt({ source: "crossref" }),
  ]);
  assert.deepEqual(
    chips.map((chip) => [chip.order, chip.label, chip.state, chip.detail]),
    [
      [1, "Crossref", "retracted", "Ditarik"],
      [2, "OpenAlex", "skipped", null],
      [3, "DOAJ", "skipped", null],
    ],
  );
  assert.equal(chips[0]?.tone, "error");
  assert.equal(chips[1]?.tone, "neutral");
});

test("buildSourceTrace_menandai_perbedaan_metadata_dan_ketiadaan", () => {
  const mismatch = buildSourceTrace(reference({ status: "review" }), [
    attempt({ source: "crossref" }),
  ]);
  assert.equal(mismatch[0]?.state, "mismatch");
  assert.equal(mismatch[0]?.tone, "warning");

  const missing = buildSourceTrace(reference({ status: "review" }), [
    attempt({ found: false, http_status: 404, source: "crossref" }),
  ]);
  assert.equal(missing[0]?.state, "not_found");
  assert.equal(sourceTraceStateLabel(missing[0]!), "Tidak ditemukan");
});

test("buildSourceTrace_menampilkan_gangguan_sumber_tanpa_menuduh", () => {
  const chips = buildSourceTrace(reference({ status: "review" }), [
    attempt({
      error_code: "UPSTREAM_TIMEOUT",
      found: false,
      http_status: 504,
      source: "crossref",
    }),
    attempt({
      error_code: "UPSTREAM_RATE_LIMITED",
      found: false,
      http_status: 429,
      source: "openalex",
    }),
  ]);
  assert.equal(chips[0]?.state, "unavailable");
  assert.equal(chips[0]?.detail, "Timeout (504)");
  assert.equal(sourceTraceStateLabel(chips[0]!), "Timeout (504)");
  assert.equal(chips[1]?.detail, "Batas antrean");
  assert.equal(chips[1]?.tone, "warning");
});

test("buildSourceTrace_memakai_percobaan_terbaru_per_sumber", () => {
  const chips = buildSourceTrace(reference(), [
    attempt({
      created_at: "2026-12-12T13:00:00Z",
      found: false,
      http_status: 404,
    }),
    attempt({ created_at: "2026-12-12T13:05:00Z", found: true }),
  ]);
  assert.equal(chips[0]?.state, "matched");
  assert.equal(chips[0]?.detail, "Cocok");
});

test("comparison_rows_memakai_ambang_kecocokan_metadata", () => {
  const match: MetadataMatch = {
    authors: 0.75,
    journal: 0.95,
    title: 0.98,
    year_match: false,
  };
  const view = referenceViewFromReference(
    reference({
      metadata_match: match,
      status: "review",
      verified_via: null,
    }),
    9,
  );
  assert.equal(view.comparisonHeading, "Catatan Sumber terbuka");
  assert.deepEqual(
    view.comparisonRows.map((row) => [row.label, row.tone]),
    [
      ["Judul", "success"],
      ["Penulis", "error"],
      ["Jurnal", "success"],
      ["Tahun", "error"],
    ],
  );
});

test("orderReferenceViewsForReview_mengutamakan_masalah_lalu_tinjauan", () => {
  const views = [
    referenceViewFromReference(reference({ id: "v", status: "verified" }), 1),
    referenceViewFromReference(reference({ id: "r", status: "review" }), 2),
    referenceViewFromReference(reference({ id: "p", status: "problem" }), 3),
  ];
  const ordered = orderReferenceViewsForReview(views);
  assert.deepEqual(
    ordered.map((view) => view.reference.id),
    ["p", "r", "v"],
  );
  assert.deepEqual(
    ordered.map((view) => view.number),
    [3, 2, 1],
  );
});

test("referenceListFooter_menjelaskan_sisa_entri_terverifikasi", () => {
  const counts = countsFromViews(DEMO_REFERENCE_VIEWS);
  assert.equal(
    referenceListFooter(5, counts),
    "Menampilkan 5 dari 15 entri · 10 entri lainnya Terverifikasi",
  );
  assert.equal(
    referenceListFooter(15, counts),
    "Menampilkan 15 dari 15 entri",
  );
  assert.equal(referenceListFooter(0, counts), "Menampilkan 0 dari 15 entri · 15 entri lainnya");
});

test("countsFromViews_dan_summary_sesuai_data_demo", () => {
  const counts = countsFromViews(DEMO_REFERENCE_VIEWS);
  assert.deepEqual(counts, {
    problem: 1,
    review: 2,
    total: 15,
    verified: 12,
  });
  assert.equal(
    referenceSummaryLine(counts),
    "12 Terverifikasi · 2 Perlu Ditinjau · 1 Bermasalah",
  );
});

test("sourceName_memberi_nama_terbaca_atau_netral", () => {
  assert.equal(sourceName("doaj"), "DOAJ");
  assert.equal(sourceName(null), "Sumber terbuka");
});
