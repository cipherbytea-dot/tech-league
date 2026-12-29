import assert from "node:assert/strict";
import test from "node:test";

import {
  LANDING_LOGIN_HREF,
  LANDING_SIGNUP_HREF,
  landingAccountLinks,
  landingDrawerAccountLink,
  landingPrimaryCta,
} from "@/lib/landing/session";

test("landing_cta_tamu_mengarah_ke_pendaftaran", () => {
  assert.deepEqual(landingPrimaryCta(false), {
    href: LANDING_SIGNUP_HREF,
    label: "Buat akun",
  });
  assert.deepEqual(landingDrawerAccountLink(false), {
    href: LANDING_LOGIN_HREF,
    label: "Masuk",
  });
});

test("landing_cta_pengguna_bersesi_mengarah_ke_dasbor", () => {
  assert.deepEqual(landingPrimaryCta(true), {
    href: "/beranda",
    label: "Buka dasbor",
  });
  assert.deepEqual(landingDrawerAccountLink(true), {
    href: "/beranda",
    label: "Buka dasbor",
  });
});

test("landing_tautan_akun_menyesuaikan_status_sesi", () => {
  assert.deepEqual(landingAccountLinks(false), [
    { href: "/login?next=%2Fberanda", label: "Masuk" },
    { href: "/daftar", label: "Buat akun" },
  ]);
  assert.deepEqual(landingAccountLinks(true), [
    { href: "/beranda", label: "Buka dasbor" },
  ]);
});
