import assert from "node:assert/strict";
import test from "node:test";

import type { ProposalType, RulesetSummary } from "@/lib/api/types";
import {
  availableProposalTypes,
  resolveSchemeCode,
  schemesForProposalType,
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

test("schemesForProposalType_hanya_mengembalikan_skema_sesuai_jenis", () => {
  const rulesets = [
    ruleset("PDP-2026", "penelitian"),
    ruleset("PPS-2026", "pengabdian"),
    ruleset("PT-2026", "penelitian"),
    ruleset("PD-2026", "pendidikan"),
  ];

  assert.deepEqual(
    schemesForProposalType(rulesets, "penelitian").map((item) => item.scheme_code),
    ["PDP-2026", "PT-2026"],
  );
  assert.deepEqual(
    schemesForProposalType(rulesets, "pengabdian").map((item) => item.scheme_code),
    ["PPS-2026"],
  );
});

test("schemesForProposalType_mengabaikan_ruleset_tanpa_jenis", () => {
  const rulesets = [ruleset("LAMA-2026"), ruleset("PDP-2026", "penelitian")];

  assert.deepEqual(
    schemesForProposalType(rulesets, "penelitian").map((item) => item.scheme_code),
    ["PDP-2026"],
  );
});

test("availableProposalTypes_hanya_jenis_yang_punya_skema", () => {
  const rulesets = [
    ruleset("PPS-2026", "pengabdian"),
    ruleset("PDP-2026", "penelitian"),
    ruleset("PT-2026", "penelitian"),
  ];

  assert.deepEqual(availableProposalTypes(rulesets), [
    "penelitian",
    "pengabdian",
  ]);
});

test("availableProposalTypes_memakai_urutan_baku_tanpa_duplikat", () => {
  const rulesets = [
    ruleset("PD-2026", "pendidikan"),
    ruleset("PDP-2026", "penelitian"),
    ruleset("PPS-2026", "pengabdian"),
    ruleset("PT-2026", "penelitian"),
  ];

  assert.deepEqual(availableProposalTypes(rulesets), [
    "penelitian",
    "pengabdian",
    "pendidikan",
  ]);
});

test("availableProposalTypes_kosong_bila_tidak_ada_ruleset_berjenis", () => {
  assert.deepEqual(availableProposalTypes([]), []);
  assert.deepEqual(availableProposalTypes([ruleset("LAMA-2026")]), []);
});

test("resolveSchemeCode_mempertahankan_skema_yang_masih_cocok", () => {
  const schemes = [
    ruleset("PDP-2026", "penelitian"),
    ruleset("PT-2026", "penelitian"),
  ];

  assert.equal(resolveSchemeCode("PT-2026", schemes), "PT-2026");
});

test("resolveSchemeCode_mengganti_skema_tidak_cocok_dengan_yang_pertama", () => {
  const schemes = [ruleset("PPS-2026", "pengabdian")];

  assert.equal(resolveSchemeCode("PDP-2026", schemes), "PPS-2026");
});

test("resolveSchemeCode_mengosongkan_skema_bila_tidak_ada_pilihan", () => {
  assert.equal(resolveSchemeCode("PDP-2026", []), "");
});
