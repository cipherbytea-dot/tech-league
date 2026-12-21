/**
 * Penyelarasan jenis proposal dengan skema yang dipilih.
 *
 * Backend menolak kombinasi skema dan jenis proposal yang tidak cocok
 * (`RULESET_TYPE_MISMATCH`). Skema bisa punya lebih dari satu ruleset aktif
 * dengan jenis berbeda, jadi daftar yang diizinkan adalah gabungan jenis dari
 * semua ruleset pada `scheme_code` yang sama.
 */

import type { ProposalType, RulesetSummary } from "@/lib/api/types";

/** Jenis proposal yang tersedia untuk satu kode skema, tanpa duplikat. */
export function allowedProposalTypes(
  rulesets: RulesetSummary[],
  schemeCode: string,
): ProposalType[] {
  if (!schemeCode) {
    return [];
  }
  const types = new Set<ProposalType>();
  for (const ruleset of rulesets) {
    if (ruleset.scheme_code !== schemeCode) {
      continue;
    }
    if (ruleset.proposal_type) {
      types.add(ruleset.proposal_type);
    }
  }
  return [...types];
}

/**
 * Kembalikan jenis yang tetap valid; bila tidak, pilih jenis pertama yang
 * diizinkan. Daftar kosong berarti aturan belum dimuat, jadi nilai dipertahankan.
 */
export function resolveProposalType(
  current: ProposalType,
  allowed: ProposalType[],
): ProposalType {
  if (allowed.length === 0 || allowed.includes(current)) {
    return current;
  }
  return allowed[0] ?? current;
}
