import assert from "node:assert/strict";
import test from "node:test";

import { ApiError } from "@/lib/api/client";

import { approvalErrorMessage, retrySendErrorMessage } from "./errors";

test("approvalErrorMessage_memeta_kode_galat_persetujuan_final", () => {
  assert.match(
    approvalErrorMessage(new ApiError(403, "FORBIDDEN", "x"), "fallback"),
    /pemilik proyek/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "INCOMPLETE_APPROVAL", "x"), "fallback"),
    /belum diputuskan/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "ALREADY_DECIDED", "x"), "fallback"),
    /sudah tercatat/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "APPROVAL_NOT_PENDING", "x"), "fallback"),
    /tidak sedang menunggu keputusan/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "IDEMPOTENCY_CONFLICT", "x"), "fallback"),
    /kunci yang sama/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(422, "POLICY_VIOLATION", "x"), "fallback"),
    /tidak memenuhi aksi revisi/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(400, "VALIDATION_ERROR", "x"), "fallback"),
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
    "Keadaan Persetujuan Final di server sudah berubah. Muat ulang lalu periksa kembali.",
  );
});

test("approvalErrorMessage_menangani_galat_jaringan_dan_galat_lain", () => {
  assert.equal(
    approvalErrorMessage(new TypeError("fetch gagal"), "fallback"),
    "Tidak dapat menghubungi server. Periksa koneksi lalu coba lagi.",
  );
  assert.equal(approvalErrorMessage(new Error("lain"), "fallback"), "fallback");
});

test("approvalErrorMessage_memeta_kode_kirim_ulang_paket", () => {
  assert.match(
    approvalErrorMessage(new ApiError(409, "APPROVAL_REQUIRED", "x"), "fallback"),
    /Persetujuan Final belum lengkap/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "RUN_NOT_ACTIVE", "x"), "fallback"),
    /berstatus gagal/,
  );
  assert.match(
    approvalErrorMessage(new ApiError(409, "ALREADY_SENT", "x"), "fallback"),
    /sudah terkirim/,
  );
});

test("retrySendErrorMessage_membedakan_endpoint_belum_tersedia_dan_galat_lain", () => {
  assert.match(
    retrySendErrorMessage(new ApiError(404, "INTERNAL", "Permintaan gagal.")),
    /belum tersedia di server/,
  );
  assert.match(
    retrySendErrorMessage(new ApiError(404, "NOT_FOUND", "x")),
    /tidak ditemukan/,
  );
  assert.match(
    retrySendErrorMessage(new TypeError("fetch gagal")),
    /Tidak dapat menghubungi server/,
  );
  assert.match(
    retrySendErrorMessage(new Error("lain")),
    /Paket final gagal dikirim ulang/,
  );
});
