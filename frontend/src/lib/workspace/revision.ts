import type { FindingView } from "./model";

export interface MarkedRevisionInput {
  findingId: string;
  title: string;
  note: string;
  includeChecklist: boolean;
}

export type MarkedRevision = MarkedRevisionInput;

export const REVISION_FALLBACK_NOTE =
  "Tindak lanjuti temuan ini sesuai panduan sebelum proposal dikirim.";

export const REVISION_STORAGE_NOTE =
  "Catatan disimpan di peramban ini. Berkas asli tidak diubah dan gerbang persetujuan tidak dilewati.";

/** Isi awal catatan revisi; hanya usulan teks, bukan penulisan permanen. */
export function revisionNotePrefill(view: FindingView): string {
  if (view.revisionNotePrefill?.trim()) {
    return view.revisionNotePrefill.trim();
  }
  if (view.suggestedAction?.trim()) {
    return `Tindak lanjuti usulan: ${view.suggestedAction.trim()}`;
  }
  return REVISION_FALLBACK_NOTE;
}

/** Subjudul modal: judul temuan diikuti halaman bukti panduan dan draf. */
export function revisionDialogSubtitle(view: FindingView): string {
  const parts = [view.title];
  parts.push(
    view.guidePage === null ? "Panduan tanpa halaman" : `Panduan hal. ${view.guidePage}`,
  );
  parts.push(view.draftPage === null ? "Seluruh draf" : `Draf hal. ${view.draftPage}`);
  return parts.join(" · ");
}

export function normalizeRevisionNote(note: string): string {
  const trimmed = note.trim();
  return trimmed.length > 0 ? trimmed : REVISION_FALLBACK_NOTE;
}

/** Menyimpan tanda revisi hanya pada state peramban, bukan server. */
export function saveMarkedRevision(
  current: Record<string, MarkedRevision>,
  input: MarkedRevisionInput,
): Record<string, MarkedRevision> {
  return {
    ...current,
    [input.findingId]: {
      ...input,
      note: normalizeRevisionNote(input.note),
    },
  };
}

export function isFindingMarked(
  revisions: Record<string, MarkedRevision>,
  findingId: string,
): boolean {
  return findingId in revisions;
}

export function revisionSavedNotice(revision: MarkedRevision): string {
  const checklist = revision.includeChecklist
    ? " Catatan juga masuk daftar periksa lokal halaman Persetujuan."
    : "";
  return `Tanda revisi untuk "${revision.title}" disimpan di peramban ini.${checklist} Berkas asli tidak diubah dan persetujuan tidak dilewati.`;
}
