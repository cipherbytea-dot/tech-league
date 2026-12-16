import assert from "node:assert/strict";
import test from "node:test";

import { MAX_UPLOAD_BYTES, MAX_UPLOAD_MB } from "@/lib/new-project/constants";

import { normalizeNote, NOTE_MAX_CHARS, validateEndorsementUpload } from "./validation";

test("validateEndorsementUpload_menerima_pdf_dalam_batas_dan_menormalkan_catatan", () => {
  assert.deepEqual(
    validateEndorsementUpload({ name: "Pengesahan.PDF", size: 2048 }, "  Siap  "),
    { normalizedNote: "Siap", ok: true },
  );
  assert.deepEqual(
    validateEndorsementUpload({ name: "pengesahan.pdf", size: 1 }, "   "),
    { normalizedNote: null, ok: true },
  );
});

test("validateEndorsementUpload_menolak_berkas_bukan_pdf_atau_kosong", () => {
  assert.deepEqual(
    validateEndorsementUpload({ name: "pengesahan.docx", size: 2048 }, ""),
    { error: "Berkas pengesahan harus berformat PDF.", ok: false },
  );
  assert.deepEqual(validateEndorsementUpload(null, ""), {
    error: "Pilih berkas PDF pengesahan terlebih dahulu.",
    ok: false,
  });
  assert.deepEqual(validateEndorsementUpload({ name: "pengesahan.pdf", size: 0 }, ""), {
    error: "Berkas kosong tidak dapat diunggah.",
    ok: false,
  });
});

test("validateEndorsementUpload_menolak_berkas_melebihi_batas_unggah", () => {
  assert.deepEqual(
    validateEndorsementUpload({ name: "besar.pdf", size: MAX_UPLOAD_BYTES + 1 }, ""),
    { error: `Berkas melebihi batas ${MAX_UPLOAD_MB} MB.`, ok: false },
  );
  const exactlyMax = validateEndorsementUpload(
    { name: "pas.pdf", size: MAX_UPLOAD_BYTES },
    "",
  );
  assert.equal(exactlyMax.ok, true);
});

test("validateEndorsementUpload_menolak_catatan_terlalu_panjang", () => {
  const longNote = "a".repeat(NOTE_MAX_CHARS + 1);
  assert.deepEqual(
    validateEndorsementUpload({ name: "pengesahan.pdf", size: 100 }, longNote),
    { error: `Catatan maksimum ${NOTE_MAX_CHARS} karakter.`, ok: false },
  );
});

test("normalizeNote_mengubah_teks_kosong_menjadi_null", () => {
  assert.equal(normalizeNote("  catatan  "), "catatan");
  assert.equal(normalizeNote("\n\t "), null);
});
