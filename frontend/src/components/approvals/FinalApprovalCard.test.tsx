import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { demoApprovalData } from "@/lib/approvals/demo";
import type { ApprovalData } from "@/lib/approvals/model";

import { FinalApprovalCard } from "./FinalApprovalCard";

const PENDING = demoApprovalData("menunggu");
const SENT = demoApprovalData("terkirim");

function renderCard(
  data: ApprovalData,
  confirmed: boolean,
  busy = false,
): string {
  return renderToStaticMarkup(
    <FinalApprovalCard
      busy={busy}
      confirmed={confirmed}
      data={data}
      onConfirmedChange={() => {}}
      onRetrySend={() => {}}
      onSubmit={() => {}}
      retryingSend={false}
    />,
  );
}

function submitButtonTag(html: string): string {
  const match = html.match(/<button[^>]*>[\s\S]*?<\/button>/);
  assert.ok(match, "tombol Persetujuan Final harus dirender");
  return match[0];
}

test("kartu_persetujuan_final_menonaktifkan_simpan_sebelum_konfirmasi", () => {
  const html = renderCard(PENDING, false);

  assert.match(html, /type="checkbox"/);
  assert.equal(/<input[^>]*checked=""/.test(html), false);
  assert.match(submitButtonTag(html), /\sdisabled=""/);
  assert.equal(html.includes("Kirim Ulang Paket"), false);
});

test("kartu_persetujuan_final_mengaktifkan_simpan_setelah_konfirmasi_lengkap", () => {
  const html = renderCard(PENDING, true);

  assert.match(html, /<input[^>]*checked=""/);
  assert.equal(/\sdisabled=""/.test(submitButtonTag(html)), false);
});

test("kartu_persetujuan_final_menonaktifkan_simpan_saat_proses_berjalan", () => {
  const html = renderCard(PENDING, true, true);

  assert.match(submitButtonTag(html), /\sdisabled=""/);
  assert.ok(html.includes("Menyimpan..."));
});

test("kartu_persetujuan_final_menonaktifkan_simpan_bila_ada_temuan_belum_diputuskan", () => {
  const decisions = { ...PENDING.decisions };
  delete decisions["demo-approval-finding-01"];
  const html = renderCard({ ...PENDING, decisions }, true);

  assert.match(submitButtonTag(html), /\sdisabled=""/);
});

test("kartu_persetujuan_final_tidak_menampilkan_simpan_setelah_persetujuan_tersimpan", () => {
  const html = renderCard(SENT, false);

  assert.ok(html.includes("Tersimpan"));
  assert.equal(html.includes("Simpan Persetujuan Final"), false);
  assert.equal(html.includes("Kirim Ulang Paket"), false);
});
