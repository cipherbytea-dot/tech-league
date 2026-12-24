/**
 * Jenis proposal memilih pustaka aturan yang tersedia. Skema dan gaya pustaka
 * tidak lagi dipilih pengguna; keduanya disimpulkan dari aturan dan draf.
 */

import type { ProposalType, RulesetSummary } from "@/lib/api/types";
import { PROPOSAL_TYPE_OPTIONS } from "@/lib/new-project/constants";

/** Ruleset yang tersedia untuk satu jenis proposal, urutan API dipertahankan. */
export function rulesetsForProposalType(
  rulesets: RulesetSummary[],
  proposalType: ProposalType,
): RulesetSummary[] {
  return rulesets.filter((ruleset) => ruleset.proposal_type === proposalType);
}

/** Jenis yang punya minimal satu ruleset, dalam urutan baku dropdown. */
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
