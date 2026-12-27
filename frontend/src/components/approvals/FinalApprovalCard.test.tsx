import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { demoApprovalData } from "@/lib/approvals/demo";

import { FinalApprovalCard } from "./FinalApprovalCard";

const noop = () => {};
const confirmedNoop = async () => ({ ok: true as const });

test("kartu_menunggu_menampilkan_aksi_bulk_dan_simpan", () => {
  const html = renderToStaticMarkup(
    <FinalApprovalCard
      busy={false}
      confirmed={false}
      data={demoApprovalData("menunggu")}
      onApproveAll={noop}
      onConfirmedChange={noop}
      onSubmit={noop}
      onSubmitConfirmed={confirmedNoop}
    />,
  );
  assert.ok(html.includes("Simpan Persetujuan Final"));
  assert.ok(html.includes(">Setuju</button>"));
  assert.ok(html.includes("Setujui Semua"));
});

test("kartu_selesai_otomatis_menampilkan_ringkasan_baca_saja", () => {
  const html = renderToStaticMarkup(
    <FinalApprovalCard
      busy={false}
      confirmed={false}
      data={demoApprovalData("terkirim")}
      onApproveAll={noop}
      onConfirmedChange={noop}
      onSubmit={noop}
      onSubmitConfirmed={confirmedNoop}
    />,
  );
  assert.ok(html.includes("Diputuskan Otomatis"));
  assert.ok(html.includes("diputuskan otomatis oleh sistem"));
  assert.ok(html.includes("Lihat Riwayat"));
  assert.ok(html.includes("Buka Ruang Kerja"));
  assert.ok(!html.includes("Simpan Persetujuan Final"));
  assert.ok(!html.includes(">Setuju</button>"));
  assert.ok(!html.includes("Setujui Semua"));
});
