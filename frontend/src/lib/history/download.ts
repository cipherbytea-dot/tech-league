import { APPENDIX_DISCLAIMER, type HistoryData } from "./model";

/** Nama berkas lampiran audit; dipakai juga di tampilan cetak. */
export function appendixFilename(projectId: string): string {
  const clean = projectId.replace(/[^a-zA-Z0-9_-]/g, "").toUpperCase();
  return `Lampiran_Riwayat_Audit_${clean || "PROYEK"}.pdf`;
}

/** Isi teks pengganti berkas final pada mode demo sintetis. */
export function buildDemoFinalText(data: HistoryData): string {
  const lines = [
    "TELISIK — BERKAS FINAL SINTETIS (MODE DEMO)",
    "",
    `Judul: ${data.title}`,
    `Skema: ${data.schemeName}`,
    `Versi: ${data.latestVersion} · ${data.latestChipLabel}`,
    "",
    "Ringkasan perubahan:",
    ...data.versions
      .filter((version) => version.isFinal)
      .map((version) => `- ${version.summary}`),
    "",
    "Catatan: ini berkas teks sintetis untuk mode demo, bukan naskah proposal asli.",
    APPENDIX_DISCLAIMER,
  ];
  return lines.join("\n");
}

export function demoFinalFilename(version: string): string {
  const safeVersion = version.replace(/[^a-zA-Z0-9]/g, "");
  return `Proposal_Demo_${safeVersion}_Final.demo.txt`;
}

/** Memicu unduhan Blob di peramban; tidak dipakai saat pengujian Node. */
export function triggerBlobDownload(blob: Blob, filename: string): void {
  if (typeof window === "undefined" || typeof document === "undefined") {
    return;
  }
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

export function downloadText(content: string, filename: string): void {
  triggerBlobDownload(new Blob([content], { type: "text/plain;charset=utf-8" }), filename);
}
