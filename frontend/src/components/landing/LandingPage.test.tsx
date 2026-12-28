import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { LandingPage } from "@/components/landing/LandingPage";

test("landing_page_menampilkan_klaim_produk_dan_cta_utama", () => {
  const html = renderToStaticMarkup(<LandingPage />);

  assert.ok(html.includes("Periksa proposal"));
  assert.ok(html.includes("sebelum dikirim"));
  assert.ok(html.includes('href="/daftar"'));
  assert.ok(html.includes('href="/login?next=%2Fberanda"'));
  assert.ok(html.includes("Lewati ke konten"));
  assert.ok(html.includes('id="main-content"'));
});

test("landing_page_menampilkan_tiga_status_referensi_resmi", () => {
  const html = renderToStaticMarkup(<LandingPage />);

  assert.ok(html.includes("Terverifikasi"));
  assert.ok(html.includes("Perlu Ditinjau"));
  assert.ok(html.includes("Bermasalah"));
  assert.ok(html.includes("Tidak ditemukan bukan berarti palsu."));
});

test("landing_page_menyebut_batas_klaim_dan_masa_simpan", () => {
  const html = renderToStaticMarkup(<LandingPage />);

  assert.ok(html.includes("bukan keputusan resmi pemberi dana atau lembaga"));
  assert.ok(html.includes("dihapus 7 hari setelah proyek dibuat"));
  assert.ok(html.includes("Berkas asli tidak ditimpa"));
  assert.ok(html.includes("Persetujuan Final diputuskan otomatis"));
});
