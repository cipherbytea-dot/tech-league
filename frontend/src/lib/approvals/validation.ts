import {
  MAX_UPLOAD_BYTES,
  MAX_UPLOAD_MB,
} from "@/lib/new-project/constants";

export const NOTE_MAX_CHARS = 1000;

export interface EndorsementFileCandidate {
  name: string;
  size: number;
}

export type EndorsementValidation =
  | { ok: true; normalizedNote: string | null }
  | { ok: false; error: string };

export function normalizeNote(note: string): string | null {
  const trimmed = note.trim();
  return trimmed ? trimmed : null;
}

/**
 * Validasi unggahan pengesahan sebelum menyentuh jaringan: PDF, ukuran
 * dalam batas unggahan proyek, dan catatan tidak melebihi batas kontrak.
 */
export function validateEndorsementUpload(
  file: EndorsementFileCandidate | null,
  note: string,
): EndorsementValidation {
  if (!file) {
    return { error: "Pilih berkas PDF pengesahan terlebih dahulu.", ok: false };
  }
  if (!file.name.trim().toLowerCase().endsWith(".pdf")) {
    return { error: "Berkas pengesahan harus berformat PDF.", ok: false };
  }
  if (file.size <= 0) {
    return { error: "Berkas kosong tidak dapat diunggah.", ok: false };
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return {
      error: `Berkas melebihi batas ${MAX_UPLOAD_MB} MB.`,
      ok: false,
    };
  }
  if (note.length > NOTE_MAX_CHARS) {
    return {
      error: `Catatan maksimum ${NOTE_MAX_CHARS} karakter.`,
      ok: false,
    };
  }
  return { normalizedNote: normalizeNote(note), ok: true };
}
