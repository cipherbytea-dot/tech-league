import assert from "node:assert/strict";
import test from "node:test";
import { NextRequest } from "next/server";

import { ACCESS_TOKEN_KEY, TOKEN_EXPIRY_KEY } from "@/lib/auth/token";
import { middleware } from "@/middleware";

function makeRequest(pathname: string, hasValidSession: boolean): NextRequest {
  const headers = hasValidSession
    ? {
        cookie: `${ACCESS_TOKEN_KEY}=token-abc; ${TOKEN_EXPIRY_KEY}=${Date.now() + 60_000}`,
      }
    : undefined;
  return new NextRequest(`http://localhost${pathname}`, { headers });
}

test("middleware_membiarkan_landing_terbuka_untuk_tamu", () => {
  const response = middleware(makeRequest("/", false));
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("location"), null);
});

test("middleware_tidak_mengalihkan_pengguna_bersesi_dari_landing", () => {
  const response = middleware(makeRequest("/", true));
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("location"), null);
});

test("middleware_mengalihkan_tamu_dari_dasbor_ke_login", () => {
  const response = middleware(makeRequest("/beranda", false));
  assert.equal(response.status, 307);
  assert.equal(
    response.headers.get("location"),
    "http://localhost/login?next=%2Fberanda",
  );
});

test("middleware_mengizinkan_pengguna_bersesi_membuka_dasbor", () => {
  const response = middleware(makeRequest("/beranda", true));
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("location"), null);
});
