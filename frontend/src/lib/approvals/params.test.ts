import assert from "node:assert/strict";
import test from "node:test";

import { parseApprovalParams } from "./params";

test("parseApprovalParams_memberi_bawaan_pengusul_tahap_1", () => {
  assert.deepEqual(parseApprovalParams({}), {
    role: "pengusul",
    scenario: "pengusul",
  });
});

test("parseApprovalParams_memilih_skenario_peninjau_dari_peran", () => {
  assert.deepEqual(parseApprovalParams({ peran: "peninjau" }), {
    role: "peninjau",
    scenario: "peninjau",
  });
  assert.deepEqual(parseApprovalParams({ peran: "peninjau", skenario: "terkirim" }), {
    role: "peninjau",
    scenario: "terkirim",
  });
  assert.deepEqual(parseApprovalParams({ skenario: "ditolak" }), {
    role: "peninjau",
    scenario: "ditolak",
  });
});

test("parseApprovalParams_menggabungkan_peran_eksplisit_dengan_skenario", () => {
  assert.deepEqual(parseApprovalParams({ peran: "pengusul", skenario: "peninjau" }), {
    role: "pengusul",
    scenario: "peninjau",
  });
});

test("parseApprovalParams_mengabaikan_nilai_tak_dikenal_dan_mengambil_yang_pertama", () => {
  assert.deepEqual(parseApprovalParams({ peran: "tamu", skenario: "acak" }), {
    role: "pengusul",
    scenario: "pengusul",
  });
  assert.deepEqual(
    parseApprovalParams({
      peran: ["peninjau", "pengusul"],
      skenario: ["terkirim", "ditolak"],
    }),
    { role: "peninjau", scenario: "terkirim" },
  );
});

test("parseApprovalParams_menolak_array_kosong", () => {
  assert.deepEqual(parseApprovalParams({ peran: [], skenario: [] }), {
    role: "pengusul",
    scenario: "pengusul",
  });
});
