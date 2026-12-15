import assert from "node:assert/strict";
import test from "node:test";

import { DEMO_FINDINGS } from "./demo";
import {
  isFindingMarked,
  normalizeRevisionNote,
  REVISION_FALLBACK_NOTE,
  revisionDialogSubtitle,
  revisionNotePrefill,
  revisionSavedNotice,
  saveMarkedRevision,
} from "./revision";

test("revisionNotePrefill_memakai_teks_sintetis_temuan", () => {
  const finding = DEMO_FINDINGS[0];
  assert.ok(finding);
  assert.equal(
    revisionNotePrefill(finding),
    "Kurangi pos peralatan sensor sebesar Rp 4.800.000 agar total anggaran sesuai batas maksimal Rp 50.000.000.",
  );
});

test("revisionNotePrefill_jatuh_ke_saran_atau_catatan_netral", () => {
  const finding = DEMO_FINDINGS[0];
  assert.ok(finding);
  assert.equal(
    revisionNotePrefill({
      ...finding,
      revisionNotePrefill: null,
      suggestedAction: "Sesuaikan anggaran.",
    }),
    "Tindak lanjuti usulan: Sesuaikan anggaran.",
  );
  assert.equal(
    revisionNotePrefill({
      ...finding,
      revisionNotePrefill: null,
      suggestedAction: null,
    }),
    REVISION_FALLBACK_NOTE,
  );
});

test("revisionDialogSubtitle_menyebut_judul_dan_halaman_bukti", () => {
  const finding = DEMO_FINDINGS[0];
  assert.ok(finding);
  assert.equal(
    revisionDialogSubtitle(finding),
    "Total anggaran melebihi batas skema · Panduan hal. 8 · Draf hal. 14",
  );
});

test("normalizeRevisionNote_mengganti_catatan_kosong_dengan_bawaan", () => {
  assert.equal(normalizeRevisionNote("  Catatan  "), "Catatan");
  assert.equal(normalizeRevisionNote("   "), REVISION_FALLBACK_NOTE);
});

test("saveMarkedRevision_menyimpan_per_temuan_tanpa_menimpa_temuan_lain", () => {
  const first = saveMarkedRevision(
    {},
    {
      findingId: "f-1",
      includeChecklist: true,
      note: "Perbaiki anggaran.",
      title: "Anggaran",
    },
  );
  const second = saveMarkedRevision(first, {
    findingId: "f-2",
    includeChecklist: false,
    note: "   ",
    title: "Spasi",
  });
  assert.equal(isFindingMarked(second, "f-1"), true);
  assert.equal(isFindingMarked(second, "f-2"), true);
  assert.equal(second["f-1"]?.note, "Perbaiki anggaran.");
  assert.equal(second["f-2"]?.note, REVISION_FALLBACK_NOTE);
  assert.equal(isFindingMarked(second, "f-3"), false);
});

test("revisionSavedNotice_menegaskan_simpan_lokal_dan_tanpa_persatujuan", () => {
  const notice = revisionSavedNotice({
    findingId: "f-1",
    includeChecklist: true,
    note: "Perbaiki.",
    title: "Anggaran",
  });
  assert.match(notice, /disimpan di peramban ini/u);
  assert.match(notice, /daftar periksa lokal/u);
  assert.match(notice, /Berkas asli tidak diubah/u);
  assert.match(notice, /persetujuan tidak dilewati/u);
});
