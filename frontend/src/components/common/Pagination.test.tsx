import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { Pagination } from "./Pagination";

function renderPagination(page: number): string {
  return renderToStaticMarkup(
    <Pagination
      end={Math.min(page * 10, 25)}
      label="Paginasi daftar temuan"
      onPageChange={() => {}}
      page={page}
      pageCount={3}
      start={(page - 1) * 10 + 1}
      total={25}
    />,
  );
}

test("Pagination_menampilkan_rentang_dan_halaman_aktif", () => {
  const html = renderPagination(1);
  assert.match(html, /role="navigation"/);
  assert.match(html, /aria-label="Paginasi daftar temuan"/);
  assert.match(html, /Menampilkan 1–10 dari 25/);
  assert.match(html, /aria-current="page"[^>]*>1</);
  assert.match(html, /disabled=""[^>]*>.*Sebelumnya/s);
});

test("Pagination_menonaktifkan_tombol_berikutnya_di_halaman_terakhir", () => {
  const html = renderPagination(3);
  assert.match(html, /Menampilkan 21–25 dari 25/);
  assert.match(html, /aria-current="page"[^>]*>3</);
  assert.match(html, /disabled=""[^>]*>.*Berikutnya/s);
});

test("Pagination_tidak_dirender_bila_hanya_satu_halaman", () => {
  const html = renderToStaticMarkup(
    <Pagination
      end={10}
      onPageChange={() => {}}
      page={1}
      pageCount={1}
      start={1}
      total={10}
    />,
  );
  assert.equal(html, "");
});
