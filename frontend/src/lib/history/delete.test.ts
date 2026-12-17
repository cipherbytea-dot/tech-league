import assert from "node:assert/strict";
import test from "node:test";

import {
  canConfirmDelete,
  deleteChecklist,
  deleteSuccessNotice,
} from "./delete";

test("deleteChecklist_menyebut_versi_dan_jumlah_referensi_nyata", () => {
  const list = deleteChecklist({ referenceCount: 15, versions: ["v1", "v2"] });
  assert.deepEqual(list, [
    "Draf proposal v1 dan v2 (.docx / .pdf)",
    "Hasil verifikasi 15 daftar pustaka & Lampiran Audit",
    "Catatan aktivitas pengusul dan peninjau",
  ]);
  const empty = deleteChecklist({ referenceCount: null, versions: [] });
  assert.equal(empty[0], "Seluruh draf proposal yang tersimpan");
  assert.equal(empty[1], "Hasil verifikasi daftar pustaka & Lampiran Audit");
});

test("canConfirmDelete_wajib_centang_eksplisit", () => {
  assert.equal(canConfirmDelete(true), true);
  assert.equal(canConfirmDelete(false), false);
});

test("deleteSuccessNotice_membedakan_mode_demo_dan_live", () => {
  assert.match(deleteSuccessNotice("demo"), /mode demo/);
  assert.match(deleteSuccessNotice("live"), /dihapus permanen/);
});
