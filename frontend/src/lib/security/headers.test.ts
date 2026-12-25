import assert from "node:assert/strict";
import test from "node:test";

import {
  buildSecurityHeaders,
  type SecurityHeader,
} from "./headers";

function valueOf(headers: SecurityHeader[], key: string): string {
  const header = headers.find((item) => item.key === key);
  assert.ok(header, `header ${key} tidak ditemukan`);
  return header.value;
}

test("buildSecurityHeaders_produksi_mengizinkan_api_dan_qr_dengan_csp_ketat", () => {
  const headers = buildSecurityHeaders({
    apiUrl: "https://api.telisik.example/v1/",
    production: true,
  });
  const csp = valueOf(headers, "Content-Security-Policy");

  assert.match(csp, /connect-src 'self' https:\/\/api\.telisik\.example(;|$)/);
  assert.match(csp, /img-src 'self' data: blob: https:\/\/api\.qrserver\.com/);
  assert.match(csp, /frame-ancestors 'none'/);
  assert.match(csp, /upgrade-insecure-requests/);
  assert.doesNotMatch(csp, /unsafe-eval/);
  assert.doesNotMatch(csp, /\bws:/);
  assert.equal(valueOf(headers, "X-Content-Type-Options"), "nosniff");
  assert.equal(valueOf(headers, "X-Frame-Options"), "DENY");
  assert.equal(
    valueOf(headers, "Referrer-Policy"),
    "strict-origin-when-cross-origin",
  );
  assert.match(valueOf(headers, "Strict-Transport-Security"), /max-age=31536000/);
});

test("buildSecurityHeaders_pengembangan_mengizinkan_eval_dan_websocket", () => {
  const headers = buildSecurityHeaders({
    apiUrl: "http://localhost:8000",
    production: false,
  });
  const csp = valueOf(headers, "Content-Security-Policy");

  assert.match(csp, /script-src 'self' 'unsafe-inline' 'unsafe-eval'/);
  assert.match(csp, /connect-src 'self' http:\/\/localhost:8000 ws: wss:/);
  assert.doesNotMatch(csp, /upgrade-insecure-requests/);
  assert.equal(
    headers.some((header) => header.key === "Strict-Transport-Security"),
    false,
  );
});

test("buildSecurityHeaders_api_relatif_atau_tidak_valid_tetap_self", () => {
  for (const apiUrl of [undefined, "", "/api", "javascript:alert(1)"]) {
    const headers = buildSecurityHeaders({ apiUrl, production: true });
    const csp = valueOf(headers, "Content-Security-Policy");
    assert.match(csp, /connect-src 'self';/);
    assert.doesNotMatch(csp, /javascript:/);
  }
});

test("buildSecurityHeaders_tidak_memakai_kutip_atau_pemisah_tambahan_dari_api", () => {
  const headers = buildSecurityHeaders({
    apiUrl: "https://api.example'; script-src *; x=",
    production: true,
  });
  const csp = valueOf(headers, "Content-Security-Policy");

  assert.match(csp, /connect-src 'self';/);
  assert.doesNotMatch(csp, /script-src \*/);
});
