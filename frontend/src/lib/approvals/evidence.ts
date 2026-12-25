import type { FindingEvidence } from "@/lib/api/types";

import type { ApprovalEvidenceView } from "./model";

/** Menyusun bukti tampilan dari medan bukti kontrak tanpa menebak halaman. */
export function approvalEvidenceView(
  evidence: FindingEvidence | null | undefined,
): ApprovalEvidenceView {
  return {
    draftPage: evidence?.draft_page ?? null,
    excerpt: evidence?.excerpt?.trim() || null,
    guidePage: evidence?.guide_page ?? null,
  };
}

export function evidencePagesLabel(evidence: ApprovalEvidenceView): string {
  const guide =
    evidence.guidePage === null
      ? "Panduan: tidak disebutkan"
      : `Panduan hal. ${evidence.guidePage}`;
  const draft =
    evidence.draftPage === null
      ? "Draf: seluruh draf"
      : `Draf hal. ${evidence.draftPage}`;
  return `${guide} · ${draft}`;
}
