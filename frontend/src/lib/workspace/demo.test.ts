import assert from "node:assert/strict";
import test from "node:test";

import {
  DEMO_AGENT_STEPS,
  DEMO_ATTEMPTS_BY_REFERENCE,
  DEMO_FINDINGS,
  DEMO_MEASUREMENT_SUMMARY,
  DEMO_REFERENCE_COUNTS,
  DEMO_REFERENCE_VIEWS,
  DEMO_TRIAGE_SUMMARY,
} from "./demo";

test("data_demo_ruang_kerja_memiliki_8_temuan_dan_15_pustaka", () => {
  assert.equal(DEMO_FINDINGS.length, 8);
  assert.deepEqual(DEMO_TRIAGE_SUMMARY, { catatan: 5, penggugur: 3 });
  assert.equal(DEMO_REFERENCE_VIEWS.length, 15);
  assert.deepEqual(DEMO_REFERENCE_COUNTS, {
    problem: 1,
    review: 2,
    total: 15,
    verified: 12,
  });
});

test("data_demo_ruang_kerja_tidak_memakai_id_ganda", () => {
  const findingIds = new Set(DEMO_FINDINGS.map((finding) => finding.id));
  assert.equal(findingIds.size, DEMO_FINDINGS.length);
  const referenceIds = new Set(
    DEMO_REFERENCE_VIEWS.map((view) => view.reference.id),
  );
  assert.equal(referenceIds.size, DEMO_REFERENCE_VIEWS.length);
});

test("data_demo_ruang_kerja_memiliki_lima_belas_langkah_selesai_dan_ringkasan_ukuran", () => {
  assert.equal(DEMO_AGENT_STEPS.length, 15);
  assert.equal(
    DEMO_AGENT_STEPS.filter((step) => step.status === "done").length,
    15,
  );
  assert.ok(
    DEMO_AGENT_STEPS.some(
      (step) => step.label === "Peninjauan hasil atas temuan pemeriksaan",
    ),
  );
  assert.equal(
    DEMO_AGENT_STEPS.some((step) => step.note === "Menunggu Anda"),
    false,
  );
  assert.equal(DEMO_MEASUREMENT_SUMMARY.available, true);
  assert.equal(DEMO_MEASUREMENT_SUMMARY.cards.length, 4);
});

test("setiap_pustaka_demo_memiliki_jejak_percobaan", () => {
  for (const view of DEMO_REFERENCE_VIEWS) {
    const attempts = DEMO_ATTEMPTS_BY_REFERENCE[view.reference.id];
    assert.ok(attempts && attempts.length > 0, view.reference.id);
  }
});

test("teks_demo_ruang_kerja_tidak_memakai_kata_vonis_terlarang", () => {
  const corpus = JSON.stringify({
    findings: DEMO_FINDINGS,
    references: DEMO_REFERENCE_VIEWS,
  }).toLowerCase();
  for (const forbidden of ["plagiat", "palsu", "dijamin lolos"]) {
    assert.equal(corpus.includes(forbidden), false, forbidden);
  }
});
