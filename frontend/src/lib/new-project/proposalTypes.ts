/**
 * Alur "jenis dulu, skema menyusul": pengguna memilih Jenis Proposal, lalu
 * Skema Proposal disaring ke skema yang tersedia untuk jenis tersebut.
 *
 * Backend menolak kombinasi jenis dan skema yang tidak cocok
 * (`RULESET_TYPE_MISMATCH`). Jenis yang ditawarkan hanya jenis yang punya
 * minimal satu skema agar tidak berakhir di pilihan tanpa skema.
 */

import type { ProposalType, RulesetSummary } from "@/lib/api/types";
import { PROPOSAL_TYPE_OPTIONS } from "@/lib/new-project/constants";

/** Skema yang tersedia untuk satu jenis proposal, urutan ruleset dipertahankan. */
export function schemesForProposalType(
  rulesets: RulesetSummary[],
  proposalType: ProposalType,
): RulesetSummary[] {
  return rulesets.filter((ruleset) => ruleset.proposal_type === proposalType);
}

/** Jenis yang punya minimal satu skema, dalam urutan baku dropdown. */
export function availableProposalTypes(
  rulesets: RulesetSummary[],
): ProposalType[] {
  const present = new Set<ProposalType>();
  for (const ruleset of rulesets) {
    if (ruleset.proposal_type) {
      present.add(ruleset.proposal_type);
    }
  }
  return PROPOSAL_TYPE_OPTIONS.map((option) => option.value).filter((value) =>
    present.has(value),
  );
}

/**
 * Pertahankan skema yang masih ada di daftar; bila tidak cocok (misalnya jenis
 * baru diganti), pilih skema pertama. Daftar kosong menghasilkan string kosong.
 */
export function resolveSchemeCode(
  current: string,
  schemes: RulesetSummary[],
): string {
  if (current && schemes.some((scheme) => scheme.scheme_code === current)) {
    return current;
  }
  return schemes[0]?.scheme_code ?? "";
}
