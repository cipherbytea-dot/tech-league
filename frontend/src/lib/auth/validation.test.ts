import assert from "node:assert/strict";
import test from "node:test";

import {
  validateLogin,
  validateRegister,
  validateResetConfirm,
  validateResetRequest,
} from "@/lib/auth/validation";

test("validateLogin_menolak_email_dan_sandi_kosong", () => {
  const result = validateLogin({ email: "", password: "" });
  assert.equal(result.valid, false);
  assert.match(result.errors.email ?? "", /Email tidak valid/);
  assert.match(result.errors.password ?? "", /wajib diisi/);
});

test("validateLogin_menolak_email_salah", () => {
  const result = validateLogin({ email: "bukan-email", password: "rahasia123!" });
  assert.equal(result.valid, false);
  assert.match(result.errors.email ?? "", /Email tidak valid/);
});

test("validateLogin_menolak_email_tanpa_titik_domain", () => {
  const result = validateLogin({ email: "rina@kampusid", password: "rahasia123!" });
  assert.equal(result.valid, false);
  assert.match(result.errors.email ?? "", /Email tidak valid/);
});

test("validateLogin_menerima_email_dan_sandi_valid", () => {
  const result = validateLogin({
    email: "rina.kusuma@kampus.ac.id",
    password: "rahasia123!",
  });
  assert.equal(result.valid, true);
  assert.deepEqual(result.errors, {});
});

test("validateRegister_menolak_sandi_tanpa_simbol", () => {
  const result = validateRegister({
    consent: true,
    email: "rina@kampus.ac.id",
    fullName: "Dr. Rina Kusuma",
    password: "rahasia123",
  });
  assert.equal(result.valid, false);
  assert.match(result.errors.password ?? "", /simbol/);
});

test("validateRegister_menolak_sandi_pendek_dan_persetujuan_kosong", () => {
  const result = validateRegister({
    consent: false,
    email: "rina@kampus.ac.id",
    fullName: "Dr. Rina Kusuma",
    password: "pendek",
  });
  assert.equal(result.valid, false);
  assert.match(result.errors.password ?? "", /minimal 8 karakter/);
  assert.match(result.errors.consent ?? "", /wajib dicentang/);
});

test("validateRegister_menolak_nama_kosong", () => {
  const result = validateRegister({
    consent: true,
    email: "rina@kampus.ac.id",
    fullName: "   ",
    password: "rahasia123!",
  });
  assert.equal(result.valid, false);
  assert.match(result.errors.fullName ?? "", /Nama pengguna/);
});

test("validateRegister_menerima_isian_lengkap", () => {
  const result = validateRegister({
    consent: true,
    email: "rina@kampus.ac.id",
    fullName: "Dr. Rina Kusuma",
    password: "rahasia123!",
  });
  assert.equal(result.valid, true);
  assert.deepEqual(result.errors, {});
});

test("validateResetRequest_menolak_email_tidak_valid", () => {
  const result = validateResetRequest({ email: "salah" });
  assert.equal(result.valid, false);
  assert.ok(result.errors.email);
});

test("validateResetConfirm_menolak_sandi_pendek_dan_tidak_sama", () => {
  const result = validateResetConfirm({
    confirmPassword: "berbeda123",
    newPassword: "pendek",
  });
  assert.equal(result.valid, false);
  assert.match(result.errors.newPassword ?? "", /minimal 8 karakter/);
  assert.match(result.errors.confirmPassword ?? "", /belum sama/);
});

test("validateResetConfirm_menerima_sandi_sama_dan_cukup_panjang", () => {
  const result = validateResetConfirm({
    confirmPassword: "rahasia123",
    newPassword: "rahasia123",
  });
  assert.equal(result.valid, true);
});
