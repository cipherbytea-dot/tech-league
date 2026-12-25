import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { ConfirmDeleteDialog } from "./ConfirmDeleteDialog";

function plainText(html: string): string {
  return html
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

test("dialog hapus menampilkan judul, isi, dan dua tombol", () => {
  const html = renderToStaticMarkup(
    <ConfirmDeleteDialog
      onClose={() => {}}
      onConfirm={() => {}}
      open
      pending={false}
    />,
  );

  assert.match(html, /role="alertdialog"/);
  assert.ok(plainText(html).includes("Hapus proyek?"));
  assert.ok(
    plainText(html).includes(
      "Apakah Anda yakin ingin menghapus proyek ini? Dokumen, revisi, dan seluruh jejaknya akan dihapus permanen. Tindakan ini tidak dapat dibatalkan.",
    ),
  );
  assert.ok(html.includes("Batal"));
  assert.ok(html.includes("Ya, Hapus"));
  assert.equal(html.includes("<input"), false);
});

test("dialog hapus menonaktifkan tombol dan menampilkan status saat pending", () => {
  const html = renderToStaticMarkup(
    <ConfirmDeleteDialog
      onClose={() => {}}
      onConfirm={() => {}}
      open
      pending
    />,
  );

  assert.ok(html.includes("Menghapus…"));
  assert.equal(html.includes(">Ya, Hapus<"), false);
  assert.match(html, /<button[^>]*disabled=""[^>]*>Batal<\/button>/);
});

test("dialog hapus tidak dirender saat tertutup", () => {
  const html = renderToStaticMarkup(
    <ConfirmDeleteDialog
      onClose={() => {}}
      onConfirm={() => {}}
      open={false}
      pending={false}
    />,
  );

  assert.equal(html, "");
});
