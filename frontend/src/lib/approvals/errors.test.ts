import assert from "node:assert/strict";
import test from "node:test";

import { ApiError } from "@/lib/api/client";

import { approvalErrorMessage } from "./errors";

test("approvalErrorMessage_memeta_kode_galat_gerbang_yang_dikenal", () => {
  assert.match(
    approvalErrorMessage(new ApiError(403, "FORBIDDEN", "x"), "fallback"),
    /hanya dapat dilakukan oleh peran yang berwenang/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "INCOMPLETE_GATE1", "x"), "fallback"),
    /belum diputuskan/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "ALREADY_DECIDED", "x"), "fallback"),
    /sudah tercatat/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "GATE_NOT_PENDING", "x"), "fallback"),
    /tidak sedang menunggu keputusan/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "REVIEWER_UNASSIGNED", "x"), "fallback"),
    /Peninjau belum ditugaskan/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "ENDORSEMENT_REQUIRED", "x"), "fallback"),
    /pengesahan/,
  );
  assert.match(
    approvalErrorMessage(
      new ApiError(400, "REJECTION_REASON_REQUIRED", "x"),
      "fallback",
    ),
    /alasan penolakan/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(422, "POLICY_VIOLATION", "x"), "fallback"),
    /tidak memenuhi aksi revisi/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(422, "VALIDATION_ERROR", "x"), "fallback"),
    /Isian keputusan belum valid/,
  );
});

test("approvalErrorMessage_memakai_pesan_server_untuk_galat_tidak_dikenal", () => {
  assert.equal(
    approvalErrorMessage(new ApiError(400, "KODE_BARU", "Pesan server"), "fallback"),
    "Pesan server",
  );
  assert.equal(
    approvalErrorMessage(new ApiError(409, "KODE_BARU", ""), "fallback"),
    "Keadaan gerbang di server sudah berubah. Muat ulang lalu periksa kembali.",
  );
});

test("approvalErrorMessage_menangani_galat_jaringan_dan_galat_lain", () => {
  assert.equal(
    approvalErrorMessage(new TypeError("fetch gagal"), "fallback"),
    "Tidak dapat menghubungi server. Periksa koneksi lalu coba lagi.",
  );
  assert.equal(approvalErrorMessage(new Error("lain"), "fallback"), "fallback");
});
