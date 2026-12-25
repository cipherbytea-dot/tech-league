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
      draftPage: 12,
      excerpt: "Margin kiri 2,54 cm.",
      guidePage: 8,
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
      draftPage: null,
      excerpt: null,
      guidePage: null,
    },
  );
  assert.deepEqual(approvalEvidenceView(null), {
    draftPage: null,
    excerpt: null,
    guidePage: null,
  });
});

test("evidencePagesLabel_menyebut_halaman_atau_kondisi_tidak_tersedia", () => {
  assert.equal(
    evidencePagesLabel({ draftPage: 12, excerpt: null, guidePage: 8 }),
    "Panduan hal. 8 · Draf hal. 12",
  );
  assert.equal(
    evidencePagesLabel({ draftPage: null, excerpt: null, guidePage: null }),
    "Panduan: tidak disebutkan · Draf: seluruh draf",
  );
});
