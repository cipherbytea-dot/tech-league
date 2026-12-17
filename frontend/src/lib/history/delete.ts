import { joinVersionLabels } from "./format";

export const DELETE_CONFIRMATION_TEXT =
  "Saya memahami penghapusan ini permanen dan tidak dapat dipulihkan.";

interface DeleteChecklistInput {
  versions: string[];
  referenceCount: number | null;
}

/** Daftar berkas dan catatan yang ikut terhapus, disusun dari data nyata. */
export function deleteChecklist({ versions, referenceCount }: DeleteChecklistInput): string[] {
  const draftLine =
    versions.length > 0
      ? `Draf proposal ${joinVersionLabels(versions)} (.docx / .pdf)`
      : "Seluruh draf proposal yang tersimpan";
  const referenceLine =
    referenceCount !== null && referenceCount > 0
      ? `Hasil verifikasi ${referenceCount} daftar pustaka & Lampiran Audit`
      : "Hasil verifikasi daftar pustaka & Lampiran Audit";
  return [draftLine, referenceLine, "Catatan aktivitas pengusul dan peninjau"];
}

/** Kotak centang wajib dicentang eksplisit oleh pengguna sebelum hapus. */
export function canConfirmDelete(checked: boolean): boolean {
  return checked === true;
}

export function deleteSuccessNotice(mode: "demo" | "live"): string {
  return mode === "demo"
    ? "Data proyek dihapus di mode demo. Tidak ada data nyata yang berubah."
    : "Proyek beserta berkas dan riwayatnya telah dihapus permanen.";
}
