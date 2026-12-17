import assert from "node:assert/strict";
import test from "node:test";

import { ApiError } from "@/lib/api/client";

import {
  deleteProjectErrorMessage,
  historyErrorMessage,
  isEndpointUnavailable,
} from "./errors";

test("historyErrorMessage_memetakan_kode_dan_status_galat", () => {
  assert.match(
    historyErrorMessage(new ApiError(409, "APPROVAL_REQUIRED", "x"), "fallback"),
    /sudah terkirim dan diotorisasi Peninjau/,
  );
  assert.match(
    historyErrorMessage(new ApiError(403, "FORBIDDEN", "x"), "fallback"),
    /hanya dapat dilakukan oleh pemilik proyek/,
  );
  assert.match(
    historyErrorMessage(new ApiError(422, "VALIDATION_ERROR", "x"), "fallback"),
    /tidak memenuhi validasi server/,
  );
  assert.equal(
    historyErrorMessage(new ApiError(500, "INTERNAL", "Pesan server"), "fallback"),
    "Pesan server",
  );
  assert.equal(
    historyErrorMessage(new TypeError("fetch gagal"), "fallback"),
    "Tidak dapat menghubungi server. Periksa koneksi lalu coba lagi.",
  );
  assert.equal(historyErrorMessage(new Error("lain"), "fallback"), "fallback");
});

test("deleteProjectErrorMessage_jujur_saat_endpoint_belum_tersedia", () => {
  assert.match(
    deleteProjectErrorMessage(new ApiError(404, "NOT_FOUND", "x")),
    /Server belum menyediakan penghapusan proyek/,
  );
  assert.match(
    deleteProjectErrorMessage(new ApiError(405, "METHOD_NOT_ALLOWED", "x")),
    /Tidak ada data yang dihapus/,
  );
  assert.match(
    deleteProjectErrorMessage(new ApiError(403, "FORBIDDEN", "x")),
    /hanya dapat dilakukan oleh pemilik proyek/,
  );
});

test("isEndpointUnavailable_hanya_untuk_404_dan_405", () => {
  assert.equal(isEndpointUnavailable(new ApiError(404, "NOT_FOUND", "x")), true);
  assert.equal(isEndpointUnavailable(new ApiError(405, "X", "x")), true);
  assert.equal(isEndpointUnavailable(new ApiError(403, "FORBIDDEN", "x")), false);
  assert.equal(isEndpointUnavailable(new Error("lain")), false);
});
