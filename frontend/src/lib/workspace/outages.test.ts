import assert from "node:assert/strict";
import test from "node:test";

import {
  DEMO_NORMAL_OUTAGE_ATTEMPTS,
  DEMO_OUTAGE_ATTEMPTS,
  DEMO_REFERENCE_VIEWS,
} from "./demo";
import {
  deriveSourceOutage,
  outageRowIdentifier,
  outageTableTitle,
  pendingReferenceCount,
} from "./outages";
import { referenceViewFromReference } from "./references";

test("deriveSourceOutage_mengenali_tiga_sumber_gagal", () => {
  const outage = deriveSourceOutage(DEMO_OUTAGE_ATTEMPTS);
  assert.ok(outage);
  assert.equal(outage.failedAt, "2026-12-12T13:07:00Z");
  assert.deepEqual(
    outage.cards.map((card) => [card.label, card.detail, card.tone]),
    [
      ["Crossref", "Timeout (504)", "error"],
      ["OpenAlex", "Batas antrean", "warning"],
      ["DOAJ", "Tidak merespons", "error"],
    ],
  );
});

test("deriveSourceOutage_mengabaikan_percobaan_yang_menemukan_artikel", () => {
  assert.equal(deriveSourceOutage(DEMO_NORMAL_OUTAGE_ATTEMPTS), null);
  assert.equal(deriveSourceOutage([]), null);
});

test("deriveSourceOutage_tidak_menyimpulkan_gangguan_dari_sebagian_sumber", () => {
  const partial = DEMO_OUTAGE_ATTEMPTS.slice(0, 2);
  assert.equal(deriveSourceOutage(partial), null);
});

test("deriveSourceOutage_mengabaikan_404_biasa_sebagai_gangguan", () => {
  const notFound = DEMO_OUTAGE_ATTEMPTS.map((attempt) => ({
    ...attempt,
    error_code: null,
    http_status: 404,
  }));
  assert.equal(deriveSourceOutage(notFound), null);
});

test("outageTableTitle_menyebut_jumlah_rujukan_dalam_antrean", () => {
  assert.equal(
    outageTableTitle(15),
    "Daftar Pustaka (15 Rujukan dalam Antrean)",
  );
});

test("outageRowIdentifier_memakai_doi_atau_jurnal_dan_halaman_draf", () => {
  const view = referenceViewFromReference(
    {
      authors: "Chen et al.",
      checked_at: null,
      doi: "10.1109/JSEN.2022.3184910",
      id: "ref-1",
      journal: "IEEE Sensors Journal",
      metadata_match: null,
      raw_text: "Chen et al. (2022).",
      retraction_note: null,
      status: "review",
      title: "Low-Power IoT",
      verified_via: null,
      year: 2022,
    },
    1,
  );
  const withPage = { ...view, draftPage: 18 };
  assert.equal(
    outageRowIdentifier(withPage),
    "DOI: 10.1109/JSEN.2022.3184910 · Draf hal. 18",
  );
  assert.equal(
    outageRowIdentifier({ ...view, draftPage: null }),
    "DOI: 10.1109/JSEN.2022.3184910",
  );
});

test("pendingReferenceCount_menghitung_yang_belum_terverifikasi", () => {
  assert.equal(pendingReferenceCount(DEMO_REFERENCE_VIEWS), 3);
  assert.equal(pendingReferenceCount([]), 0);
});
