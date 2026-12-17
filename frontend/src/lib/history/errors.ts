import { ApiError } from "@/lib/api/client";

const CODE_MESSAGES: Record<string, string> = {
  APPROVAL_REQUIRED:
    "Pemantauan hanya dapat dijalankan untuk proyek yang sudah terkirim dan diotorisasi Peninjau.",
  FORBIDDEN: "Tindakan ini hanya dapat dilakukan oleh pemilik proyek.",
  NOT_FOUND: "Data proyek atau berkas tidak ditemukan.",
  PROJECT_LOCKED:
    "Proyek sudah dikunci untuk tindakan ini. Muat ulang keadaan terbaru.",
  UNAUTHENTICATED:
    "Sesi Anda belum masuk atau sudah berakhir. Silakan masuk kembali.",
  VALIDATION_ERROR:
    "Permintaan tidak memenuhi validasi server. Periksa data lalu coba lagi.",
};

const STATUS_FALLBACKS: Record<number, string> = {
  401: "Sesi Anda belum masuk atau sudah berakhir. Silakan masuk kembali.",
  403: "Tindakan ini hanya dapat dilakukan oleh pemilik proyek.",
  404: "Data proyek atau berkas tidak ditemukan.",
  405: "Fitur ini belum tersedia di server.",
  409: "Keadaan proyek di server sudah berubah. Muat ulang lalu periksa kembali.",
  422: "Permintaan tidak memenuhi validasi server. Periksa data lalu coba lagi.",
};

/** Menerjemahkan galat API riwayat menjadi pesan tindak lanjut yang jelas. */
export function historyErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiError) {
    const mapped = CODE_MESSAGES[error.code];
    if (mapped) {
      return mapped;
    }
    return STATUS_FALLBACKS[error.status] ?? (error.message || fallback);
  }
  if (error instanceof TypeError) {
    return "Tidak dapat menghubungi server. Periksa koneksi lalu coba lagi.";
  }
  return fallback;
}

/** Pesan khusus penghapusan proyek; 405 berarti rute belum tersedia. */
export function deleteProjectErrorMessage(error: unknown): string {
  if (error instanceof ApiError && (error.status === 405 || error.status === 404)) {
    return "Server belum menyediakan penghapusan proyek. Tidak ada data yang dihapus.";
  }
  if (error instanceof ApiError && error.code === "FORBIDDEN") {
    return "Penghapusan proyek hanya dapat dilakukan oleh pemilik proyek. Tidak ada data yang dihapus.";
  }
  return historyErrorMessage(error, "Proyek gagal dihapus. Tidak ada data yang dihapus.");
}

/** Endpoint opsional yang belum ada di backend biasanya menjawab 404 atau 405. */
export function isEndpointUnavailable(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 405);
}
