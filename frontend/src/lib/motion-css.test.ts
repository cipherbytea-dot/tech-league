import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const css = readFileSync(new URL("../app/globals.css", import.meta.url), "utf8");

test("animasi_lebih_lembut_memakai_kurva_dan_amplitudo_kecil", () => {
  assert.ok(
    css.includes("--ease-soft: cubic-bezier(0.25, 0.46, 0.45, 0.94);"),
  );
  assert.match(css, /@keyframes fade-in-up \{[\s\S]*?translateY\(4px\)/);
  assert.match(css, /@keyframes dialog-scale \{[\s\S]*?scale\(0\.98\)/);
  assert.match(css, /@keyframes badge-pop \{[\s\S]*?scale\(0\.96\)/);
  assert.ok(!css.includes("scale(1.08)"));
  assert.ok(!css.includes("scale(0.8)"));
  assert.ok(css.includes("transform: scale(0.99);"));
});

test("animasi_penanda_tidak_berdenyut_tanpa_henti", () => {
  assert.doesNotMatch(
    css,
    /\.animate-fade-in-up-pulse \{[^}]*infinite/,
  );
  assert.doesNotMatch(css, /\.animate-soft-pulse \{[^}]*infinite/);
  assert.doesNotMatch(css, /\.animate-float-soft \{[^}]*infinite/);
  assert.match(css, /animation: progress-sweep 2\.4s linear infinite;/);
  assert.match(css, /animation: shimmer 2s linear infinite;/);
});
