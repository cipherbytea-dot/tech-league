import assert from "node:assert/strict";
import test from "node:test";

import { approvalEvidenceView, evidencePagesLabel } from "./evidence";

test("approvalEvidenceView_memetakan_halaman_dan_kutipan_kontrak", () => {
  assert.deepEqual(
    approvalEvidenceView({
      draft_locator: null,
      draft_page: 12,
      excerpt: "  Margin kiri 2,54 cm.  ",
      guide_page: 8,
    }),
    {
      draftLocator: null,
      draftPage: 12,
      excerpt: "Margin kiri 2,54 cm.",
      guidePage: 8,
    },
  );
});

test("approvalEvidenceView_memetakan_lokasi_draf_docx_saat_halaman_null", () => {
  assert.deepEqual(
    approvalEvidenceView({
      draft_locator: { char: 0, paragraph: 7, section: 0 },
      draft_page: null,
      excerpt: "Margin kiri 2,54 cm.",
      guide_page: 12,
    }),
    {
      draftLocator: { char: 0, paragraph: 7, section: 0 },
      draftPage: null,
      excerpt: "Margin kiri 2,54 cm.",
      guidePage: 12,
    },
  );
});

test("approvalEvidenceView_mengosongkan_kutipan_kosong_dan_halaman_null", () => {
  assert.deepEqual(
    approvalEvidenceView({
      draft_locator: null,
      draft_page: null,
      excerpt: "   ",
      guide_page: null,
    }),
    {
      draftLocator: null,
      draftPage: null,
      excerpt: null,
      guidePage: null,
    },
  );
  assert.deepEqual(approvalEvidenceView(null), {
    draftLocator: null,
    draftPage: null,
    excerpt: null,
    guidePage: null,
  });
});

test("evidencePagesLabel_menyebut_halaman_atau_kondisi_tidak_tersedia", () => {
  assert.equal(
    evidencePagesLabel({
      draftLocator: null,
      draftPage: 12,
      excerpt: null,
      guidePage: 8,
    }),
    "Panduan hal. 8 · Draf hal. 12",
  );
  assert.equal(
    evidencePagesLabel({
      draftLocator: null,
      draftPage: null,
      excerpt: null,
      guidePage: null,
    }),
    "Panduan: tidak disebutkan · Draf: halaman atau lokasi tidak disebutkan",
  );
});

test("evidencePagesLabel_menyebut_bagian_dan_paragraf_dari_lokasi_docx", () => {
  assert.equal(
    evidencePagesLabel({
      draftLocator: { char: 0, paragraph: 7, section: 0 },
      draftPage: null,
      excerpt: null,
      guidePage: 12,
    }),
    "Panduan hal. 12 · Draf: bagian 1, paragraf 8",
  );
});
