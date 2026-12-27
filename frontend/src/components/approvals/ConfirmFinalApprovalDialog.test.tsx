import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { demoApprovalData } from "@/lib/approvals/demo";

import { ConfirmFinalApprovalDialog } from "./ConfirmFinalApprovalDialog";

const noop = () => {};

test("dialog_konfirmasi_menanyakan_keyakinan_sebelum_setuju", () => {
  const html = renderToStaticMarkup(
    <ConfirmFinalApprovalDialog
      busy={false}
      data={demoApprovalData("menunggu")}
      error={null}
      onClose={noop}
      onConfirm={noop}
      open
    />,
  );
  assert.ok(html.includes("Setujui Persetujuan Final?"));
  assert.ok(html.includes("Apakah Anda yakin"));
  assert.ok(html.includes("Batal"));
  assert.ok(html.includes("Ya, Setuju"));
  assert.ok(html.includes("Berkas v2 → v3"));
});

test("dialog_konfirmasi_tertutup_tidak_merender_apa_pun", () => {
  const html = renderToStaticMarkup(
    <ConfirmFinalApprovalDialog
      busy={false}
      data={demoApprovalData("menunggu")}
      error={null}
      onClose={noop}
      onConfirm={noop}
      open={false}
    />,
  );
  assert.equal(html, "");
});
