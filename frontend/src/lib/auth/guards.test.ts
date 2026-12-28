import assert from "node:assert/strict";
import test from "node:test";

import {
  APP_HOME_PATH,
  LANDING_PATH,
  hasValidSessionCookie,
  isAuthRoute,
  isProtectedRoute,
  isPublicLanding,
  landingRedirectForSession,
  loginHrefFor,
  requiresAuth,
  resolveDemoMode,
  safeNextPath,
  unauthRedirect,
} from "@/lib/auth/guards";

test("isProtectedRoute_mengenali_dasbor_rute_proyek_dan_turunannya", () => {
  assert.equal(isProtectedRoute("/beranda"), true);
  assert.equal(isProtectedRoute("/projects/new"), true);
  assert.equal(isProtectedRoute("/projects/abc/riwayat"), true);
  assert.equal(isProtectedRoute("/"), false);
  assert.equal(isProtectedRoute("/login"), false);
});

test("isPublicLanding_hanya_mengenali_beranda_publik", () => {
  assert.equal(isPublicLanding("/"), true);
  assert.equal(isPublicLanding("/beranda"), false);
  assert.equal(isPublicLanding("/login"), false);
});

test("isAuthRoute_mengenali_halaman_autentikasi", () => {
  assert.equal(isAuthRoute("/login"), true);
  assert.equal(isAuthRoute("/daftar"), true);
  assert.equal(isAuthRoute("/lupa-sandi"), true);
  assert.equal(isAuthRoute("/reset-sandi"), true);
  assert.equal(isAuthRoute("/projects/new"), false);
});

test("unauthRedirect_mengarahkan_rute_proyek_tanpa_token_ke_login", () => {
  assert.equal(
    unauthRedirect("/projects/new", "?tab=1", { hasToken: false }),
    "/login?next=%2Fprojects%2Fnew%3Ftab%3D1",
  );
});

test("requiresAuth_mencakup_dasbor_dan_rute_proyek_tetapi_tidak_landing", () => {
  assert.equal(requiresAuth("/"), false);
  assert.equal(requiresAuth("/beranda"), true);
  assert.equal(requiresAuth("/projects/new"), true);
  assert.equal(requiresAuth("/projects/abc/riwayat"), true);
  assert.equal(requiresAuth("/login"), false);
  assert.equal(requiresAuth("/daftar"), false);
});

test("unauthRedirect_mengarahkan_dasbor_tanpa_token_ke_login", () => {
  assert.equal(
    unauthRedirect("/beranda", "", { hasToken: false }),
    "/login?next=%2Fberanda",
  );
  assert.equal(
    unauthRedirect("/beranda", "", { hasToken: true }),
    null,
  );
});

test("unauthRedirect_membiarkan_landing_publik_terbuka", () => {
  assert.equal(unauthRedirect("/", "", { hasToken: false }), null);
  assert.equal(unauthRedirect("/", "", { hasToken: true }), null);
});

test("unauthRedirect_tidak_mengarahkan_bila_token_ada_atau_rute_publik", () => {
  assert.equal(
    unauthRedirect("/projects/new", "", { hasToken: true }),
    null,
  );
  assert.equal(
    unauthRedirect("/login", "", { hasToken: false }),
    null,
  );
  assert.equal(
    unauthRedirect("/share/token-abc", "", { hasToken: false }),
    null,
  );
});

test("landingRedirectForSession_mengarahkan_pengguna_bersesi_ke_dasbor", () => {
  assert.equal(landingRedirectForSession("/", true), "/beranda");
  assert.equal(landingRedirectForSession("/", false), null);
  assert.equal(landingRedirectForSession("/beranda", true), null);
});

test("safeNextPath_menolak_tujuan_luar_dan_mengizinkan_rute_lokal", () => {
  assert.equal(APP_HOME_PATH, "/beranda");
  assert.equal(LANDING_PATH, "/");
  assert.equal(safeNextPath("/projects/new"), "/projects/new");
  assert.equal(safeNextPath("https://jahat.example"), "/beranda");
  assert.equal(safeNextPath("//jahat.example"), "/beranda");
  assert.equal(safeNextPath("/\\jahat"), "/beranda");
  assert.equal(safeNextPath(null), "/beranda");
});

test("safeNextPath_mengganti_landing_dengan_dasbor", () => {
  assert.equal(safeNextPath("/"), "/beranda");
  assert.equal(safeNextPath(" / "), "/beranda");
});

test("loginHrefFor_mengenkode_tujuan_lokal", () => {
  assert.equal(loginHrefFor("/projects/a/b?x=1"), "/login?next=%2Fprojects%2Fa%2Fb%3Fx%3D1");
});

test("hasValidSessionCookie_menolak_token_kosong_dan_kedaluwarsa", () => {
  assert.equal(hasValidSessionCookie({ expiry: "2000", now: 1000 }), false);
  assert.equal(
    hasValidSessionCookie({ expiry: "500", now: 1000, token: "abc" }),
    false,
  );
  assert.equal(
    hasValidSessionCookie({ expiry: "bukan-angka", now: 1000, token: "abc" }),
    false,
  );
});

test("hasValidSessionCookie_menerima_token_belum_kedaluwarsa", () => {
  assert.equal(
    hasValidSessionCookie({ expiry: "2000", now: 1000, token: "abc" }),
    true,
  );
});

test("resolveDemoMode_mematikan_demo_saat_sesi_valid", () => {
  assert.equal(resolveDemoMode(true, true), false);
});

test("resolveDemoMode_menyalakan_demo_tanpa_sesi", () => {
  assert.equal(resolveDemoMode(true, false), true);
});

test("resolveDemoMode_tetap_mati_tanpa_env_demo", () => {
  assert.equal(resolveDemoMode(false, true), false);
  assert.equal(resolveDemoMode(false, false), false);
});
