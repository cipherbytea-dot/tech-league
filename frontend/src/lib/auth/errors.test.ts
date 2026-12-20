import assert from "node:assert/strict";
import test from "node:test";

import { ApiError } from "@/lib/api/client";

import { describeAuthError, rateLimitSeconds } from "@/lib/auth/errors";

test("describeAuthError_memetakan_kode_autentikasi", () => {
  assert.match(
    describeAuthError(new ApiError(401, "INVALID_CREDENTIALS", "x"), "fallback"),
    /Surel atau kata sandi salah/,
  );
  assert.match(
    describeAuthError(new ApiError(409, "EMAIL_TAKEN", "x"), "fallback"),
    /Sudah terdaftar|sudah terdaftar/,
  );
  assert.match(
    describeAuthError(new ApiError(409, "NAME_TAKEN", "x"), "fallback"),
    /Nama pengguna sudah digunakan/,
  );
  assert.match(
    describeAuthError(new ApiError(400, "INVALID_RESET_TOKEN", "x"), "fallback"),
    /tidak valid atau sudah kedaluwarsa/,
  );
  assert.match(
    describeAuthError(new ApiError(429, "RATE_LIMITED", "x"), "fallback"),
    /Terlalu banyak percobaan masuk/,
  );
});

test("describeAuthError_meneruskan_pesan_validasi_server", () => {
  assert.equal(
    describeAuthError(
      new ApiError(400, "VALIDATION_ERROR", "Format surel tidak valid."),
      "fallback",
    ),
    "Format surel tidak valid.",
  );
});

test("describeAuthError_menangani_galat_jaringan_dan_tidak_dikenal", () => {
  assert.match(
    describeAuthError(new TypeError("fetch gagal"), "fallback"),
    /Tidak dapat menghubungi server/,
  );
  assert.equal(describeAuthError(new Error("lain"), "fallback"), "fallback");
});

test("rateLimitSeconds_membaca_retry_after_seconds_dari_galat_429", () => {
  const error = new ApiError(429, "RATE_LIMITED", "x", null, {
    retry_after_seconds: 42.5,
  });
  assert.equal(rateLimitSeconds(error), 43);
  assert.equal(rateLimitSeconds(new ApiError(401, "INVALID_CREDENTIALS", "x")), 0);
  assert.equal(rateLimitSeconds(new TypeError("fetch gagal")), 0);
});
