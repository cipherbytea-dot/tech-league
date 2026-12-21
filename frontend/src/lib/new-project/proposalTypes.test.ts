import assert from "node:assert/strict";
import test from "node:test";

import type { ProposalType, RulesetSummary } from "@/lib/api/types";
import {
  allowedProposalTypes,
  resolveProposalType,
} from "@/lib/new-project/proposalTypes";

function ruleset(
  schemeCode: string,
  proposalType?: ProposalType,
): RulesetSummary {
  return {
    id: `${schemeCode}-${proposalType ?? "tanpa-tipe"}`,
    scheme_code: schemeCode,
    name: schemeCode,
    institution: "Instansi Uji",
    proposal_type: proposalType,
    year: 2026,
    version: 1,
    rule_count: 10,
    deadline_at: "2027-01-06T16:59:00Z",
    deadline_label: "6 Jan 2027, 23.59 WIB",
  };
}

test("allowedProposalTypes_mengambil_tipe_dari_skema_yang_sama", () => {
  const rulesets = [
    ruleset("PD-2026", "pendidikan"),
    ruleset("PDP-2026", "penelitian"),
    ruleset("PT-2026", "penelitian"),
  ];

  assert.deepEqual(allowedProposalTypes(rulesets, "PD-2026"), ["pendidikan"]);
  assert.deepEqual(allowedProposalTypes(rulesets, "PDP-2026"), ["penelitian"]);
});

test("allowedProposalTypes_menggabungkan_tipe_ganda_tanpa_duplikat", () => {
  const rulesets = [
    ruleset("PPS-2026", "pengabdian"),
    ruleset("PPS-2026", "penelitian"),
    ruleset("PPS-2026", "pengabdian"),
  ];

  assert.deepEqual(allowedProposalTypes(rulesets, "PPS-2026"), [
    "pengabdian",
    "penelitian",
  ]);
});

test("allowedProposalTypes_mengembalikan_kosong_untuk_skema_kosong", () => {
  const rulesets = [ruleset("PDP-2026", "penelitian")];

  assert.deepEqual(allowedProposalTypes(rulesets, ""), []);
});

test("allowedProposalTypes_mengabaikan_ruleset_tanpa_tipe", () => {
  const rulesets = [ruleset("PDP-2026"), ruleset("PDP-2026", "penelitian")];

  assert.deepEqual(allowedProposalTypes(rulesets, "PDP-2026"), ["penelitian"]);
  assert.deepEqual(allowedProposalTypes([ruleset("PD-2026")], "PD-2026"), []);
});

test("resolveProposalType_mempertahankan_tipe_yang_diizinkan", () => {
  assert.equal(resolveProposalType("penelitian", ["penelitian", "pengabdian"]), "penelitian");
});

test("resolveProposalType_mengoreksi_tipe_yang_tidak_cocok", () => {
  // Kasus seed: skema default PD-2026 bertipe pendidikan, form default penelitian.
  assert.equal(resolveProposalType("penelitian", ["pendidikan"]), "pendidikan");
});

test("resolveProposalType_memakai_tipe_pertama_saat_tidak_cocok", () => {
  assert.equal(
    resolveProposalType("pendidikan", ["pengabdian", "penelitian"]),
    "pengabdian",
  );
});

test("resolveProposalType_mempertahankan_tipe_saat_daftar_kosong", () => {
  assert.equal(resolveProposalType("penelitian", []), "penelitian");
});
