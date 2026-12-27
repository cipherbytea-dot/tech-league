import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { RecoveryLayout } from "./RecoveryLayout";

test("tata_letak_pemulihan_hanya_memiliki_satu_heading_utama", () => {
  const html = renderToStaticMarkup(
    <RecoveryLayout>
      <h1>Lupa Kata Sandi?</h1>
    </RecoveryLayout>,
  );

  assert.equal((html.match(/<h1/g) ?? []).length, 1);
  assert.ok(html.includes("Pemulihan Akses Meja Audit"));
});

test("tata_letak_pemulihan_menampilkan_h1_milik_halaman", () => {
  const html = renderToStaticMarkup(
    <RecoveryLayout>
      <h1>Lupa Kata Sandi?</h1>
    </RecoveryLayout>,
  );

  assert.match(html, /<h1>Lupa Kata Sandi\?<\/h1>/);
});
