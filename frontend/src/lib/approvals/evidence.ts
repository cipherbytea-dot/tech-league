import type { FindingEvidence } from "@/lib/api/types";

import type { ApprovalEvidenceView } from "./model";

/** Menyusun bukti tampilan dari medan bukti kontrak tanpa menebak halaman. */
export function approvalEvidenceView(
  evidence: FindingEvidence | null | undefined,
): ApprovalEvidenceView {
  return {
    draftLocator: evidence?.draft_locator ?? null,
    draftPage: evidence?.draft_page ?? null,
    excerpt: evidence?.excerpt?.trim() || null,
    guidePage: evidence?.guide_page ?? null,
  };
}

function guideLabel(page: number | null): string {
  return page === null ? "Panduan: tidak disebutkan" : `Panduan hal. ${page}`;
}

function draftLabel(
  page: number | null,
  locator: ApprovalEvidenceView["draftLocator"],
): string {
  if (page !== null) {
    return `Draf hal. ${page}`;
  }
  if (locator) {
    return `Draf: bagian ${locator.section + 1}, paragraf ${locator.paragraph + 1}`;
  }
  return "Draf: halaman atau lokasi tidak disebutkan";
}

export function evidencePagesLabel(evidence: ApprovalEvidenceView): string {
  return `${guideLabel(evidence.guidePage)} · ${draftLabel(evidence.draftPage, evidence.draftLocator)}`;
}
