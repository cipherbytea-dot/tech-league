import assert from "node:assert/strict";
import test from "node:test";

import {
  isAuthRoute,
  isProtectedRoute,
  loginHrefFor,
  requiresAuth,
  safeNextPath,
  unauthRedirect,
} from "@/lib/auth/guards";

test("isProtectedRoute_mengenali_rute_proyek_dan_turunannya", () => {
  assert.equal(isProtectedRoute("/projects/new"), true);
  assert.equal(isProtectedRoute("/projects/abc/riwayat"), true);
  assert.equal(isProtectedRoute("/"), false);
  assert.equal(isProtectedRoute("/login"), false);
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
    unauthRedirect("/projects/new", "?tab=1", { demo: false, hasToken: false }),
    "/login?next=%2Fprojects%2Fnew%3Ftab%3D1",
  );
});

test("requiresAuth_mencakup_beranda_dan_rute_proyek", () => {
  assert.equal(requiresAuth("/"), true);
  assert.equal(requiresAuth("/projects/new"), true);
  assert.equal(requiresAuth("/projects/abc/riwayat"), true);
  assert.equal(requiresAuth("/login"), false);
  assert.equal(requiresAuth("/daftar"), false);
});

test("unauthRedirect_mengarahkan_beranda_tanpa_token_ke_login", () => {
  assert.equal(
    unauthRedirect("/", "", { demo: false, hasToken: false }),
    "/login?next=%2F",
  );
  assert.equal(
    unauthRedirect("/", "", { demo: true, hasToken: false }),
    null,
  );
  assert.equal(
    unauthRedirect("/", "", { demo: false, hasToken: true }),
    null,
  );
});

test("unauthRedirect_tidak_mengarahkan_bila_token_ada_atau_mode_demo", () => {
  assert.equal(
    unauthRedirect("/projects/new", "", { demo: false, hasToken: true }),
    null,
  );
  assert.equal(
    unauthRedirect("/projects/new", "", { demo: true, hasToken: false }),
    null,
  );
  assert.equal(
    unauthRedirect("/login", "", { demo: false, hasToken: false }),
    null,
  );
});

test("safeNextPath_menolak_tujuan_luar_dan_mengizinkan_rute_lokal", () => {
  assert.equal(safeNextPath("/projects/new"), "/projects/new");
  assert.equal(safeNextPath("https://jahat.example"), "/");
  assert.equal(safeNextPath("//jahat.example"), "/");
  assert.equal(safeNextPath("/\\jahat"), "/");
  assert.equal(safeNextPath(null), "/");
});

test("loginHrefFor_mengenkode_tujuan_lokal", () => {
  assert.equal(loginHrefFor("/projects/a/b?x=1"), "/login?next=%2Fprojects%2Fa%2Fb%3Fx%3D1");
});
