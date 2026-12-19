import assert from "node:assert/strict";
import test from "node:test";

import { parseApprovalParams } from "./params";

test("parseApprovalParams_memberi_bawaan_menunggu", () => {
  assert.deepEqual(parseApprovalParams({}), { scenario: "menunggu" });
});

test("parseApprovalParams_memilih_skenario_terkirim", () => {
  assert.deepEqual(parseApprovalParams({ skenario: "terkirim" }), {
    scenario: "terkirim",
  });
  assert.deepEqual(parseApprovalParams({ skenario: "menunggu" }), {
    scenario: "menunggu",
  });
});

test("parseApprovalParams_memetakan_skenario_lama_ke_menunggu", () => {
  assert.deepEqual(parseApprovalParams({ skenario: "pengusul" }), {
    scenario: "menunggu",
  });
  assert.deepEqual(parseApprovalParams({ peran: "peninjau" }), {
    scenario: "menunggu",
  });
  assert.deepEqual(parseApprovalParams({ skenario: "ditolak" }), {
    scenario: "menunggu",
  });
});

test("parseApprovalParams_mengabaikan_nilai_tak_dikenal_dan_mengambil_yang_pertama", () => {
  assert.deepEqual(parseApprovalParams({ skenario: "acak" }), {
    scenario: "menunggu",
  });
  assert.deepEqual(
    parseApprovalParams({ skenario: ["terkirim", "menunggu"] }),
    { scenario: "terkirim" },
  );
  assert.deepEqual(parseApprovalParams({ skenario: [] }), {
    scenario: "menunggu",
  });
});
