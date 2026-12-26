import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { demoApprovalData } from "@/lib/approvals/demo";

import { ApprovalSavedCard } from "./ApprovalSavedCard";

const SENT = demoApprovalData("terkirim");
const FAILED = { ...SENT, runStatus: "failed" as const };

function plainText(html: string): string {
  return html
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

test("kartu_tersimpan_menampilkan_tombol_kirim_ulang_saat_run_gagal", () => {
  const html = renderToStaticMarkup(
    <ApprovalSavedCard data={FAILED} onRetrySend={() => {}} retryingSend={false} />,
  );
  const text = plainText(html);

  assert.ok(text.includes("Gagal Dilanjutkan"));
  assert.ok(text.includes("Kirim Ulang Paket"));
  assert.ok(text.includes("keputusan Persetujuan Final tidak diubah"));
  assert.equal(/<button[^>]*\sdisabled=""/.test(html), false);
});

test("kartu_tersimpan_menonaktifkan_tombol_kirim_ulang_saat_proses", () => {
  const html = renderToStaticMarkup(
    <ApprovalSavedCard data={FAILED} onRetrySend={() => {}} retryingSend />,
  );
  const text = plainText(html);

  assert.ok(text.includes("Mengirim ulang"));
  assert.equal(/<button[^>]*\sdisabled=""/.test(html), true);
});

test("kartu_tersimpan_tidak_menampilkan_kirim_ulang_saat_sudah_selesai", () => {
  const html = renderToStaticMarkup(
    <ApprovalSavedCard data={SENT} onRetrySend={() => {}} retryingSend={false} />,
  );
  const text = plainText(html);

  assert.ok(text.includes("Tersimpan"));
  assert.equal(text.includes("Kirim Ulang Paket"), false);
  assert.equal(html.includes("<button"), false);
});
