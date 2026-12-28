import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { LandingWorkbench } from "@/components/landing/LandingWorkbench";

test("workbench_menampilkan_tab_dan_panel_terverifikasi_sebagai_bawaan", () => {
  const html = renderToStaticMarkup(<LandingWorkbench />);

  assert.ok(html.includes('role="tablist"'));
  assert.ok(html.includes('aria-label="Simulasi verifikasi pustaka"'));
  assert.ok(html.includes('id="landing-wb-tab-terverifikasi"'));
  assert.ok(html.includes('aria-controls="landing-wb-panel-ditinjau"'));
  assert.ok(html.includes('aria-selected="true"'));
  assert.ok(html.includes("Transformasi Digital UMKM Pedesaan"));
  assert.ok(html.includes("2 contoh entri"));
  assert.ok(html.includes("1 contoh entri"));
  assert.ok(html.includes('id="landing-wb-panel-terverifikasi"'));
  assert.ok(!html.includes('hidden="" id="landing-wb-panel-terverifikasi"'));
  assert.ok(html.includes('hidden="" id="landing-wb-panel-ditinjau"'));
  assert.ok(html.includes('hidden="" id="landing-wb-panel-bermasalah"'));
});

test("workbench_memuat_contoh_entri_untuk_tiga_status_referensi", () => {
  const html = renderToStaticMarkup(<LandingWorkbench />);

  assert.ok(html.includes("Model Ketahanan Pangan Rumah Tangga"));
  assert.ok(html.includes("Peningkatan Stabilitas Termal Biofuel"));
  assert.ok(html.includes("Perlu ditinjau"));
  assert.ok(html.includes("Bermasalah"));
  assert.ok(html.includes("Tidak ditemukan di semua sumber"));
  assert.ok(html.includes("sudah ditarik oleh penerbit"));
});
