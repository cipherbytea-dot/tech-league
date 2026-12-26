import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { RemoveAccountDialog } from "./RemoveAccountDialog";

function plainText(html: string): string {
  return html
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

test("dialog hapus akun tidak dirender tanpa target", () => {
  const html = renderToStaticMarkup(
    <RemoveAccountDialog
      email={null}
      error={null}
      onClose={() => {}}
      onConfirm={() => {}}
      pending={false}
    />,
  );

  assert.equal(html, "");
});

test("dialog hapus akun menampilkan konfirmasi dan status awal", () => {
  const html = renderToStaticMarkup(
    <RemoveAccountDialog
      email="rina@kampus.ac.id"
      error={null}
      onClose={() => {}}
      onConfirm={() => {}}
      pending={false}
    />,
  );
  const text = plainText(html);

  assert.match(html, /role="alertdialog"/);
  assert.match(html, /aria-modal="true"/);
  assert.match(html, /aria-labelledby="remove-account-title"/);
  assert.match(html, /aria-describedby="remove-account-description"/);
  assert.match(html, /aria-busy="false"/);
  assert.ok(text.includes("rina@kampus.ac.id"));
  assert.ok(text.includes("Batal"));
  assert.ok(text.includes("Ya, hapus"));
  assert.equal(html.includes('role="alert"'), false);
});

test("dialog hapus akun mengunci tombol dan mengumumkan proses berjalan", () => {
  const html = renderToStaticMarkup(
    <RemoveAccountDialog
      email="rina@kampus.ac.id"
      error={null}
      onClose={() => {}}
      onConfirm={() => {}}
      pending
    />,
  );

  assert.match(html, /aria-busy="true"/);
  assert.equal(html.match(/<button[^>]*\sdisabled=""/g)?.length, 2);
  assert.ok(plainText(html).includes("Menghapus"));
});

test("dialog hapus akun menampilkan galat dan membuka jalan coba lagi", () => {
  const message =
    "Server gagal menghapus akun: Server sedang gangguan. Sesi dan daftar akun di peramban dipertahankan.";
  const html = renderToStaticMarkup(
    <RemoveAccountDialog
      email="rina@kampus.ac.id"
      error={message}
      onClose={() => {}}
      onConfirm={() => {}}
      pending={false}
    />,
  );
  const text = plainText(html);

  assert.match(
    html,
    /aria-describedby="remove-account-description remove-account-error"/,
  );
  assert.match(html, /aria-busy="false"/);
  assert.match(html, /role="alert"/);
  assert.ok(html.includes('id="remove-account-error"'));
  assert.ok(text.includes("dipertahankan"));
  assert.ok(text.includes("Ya, hapus"));
  assert.equal(html.match(/<button[^>]*\sdisabled=""/g), null);
});
