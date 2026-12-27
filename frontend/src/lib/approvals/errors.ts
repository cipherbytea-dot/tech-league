import { ApiError } from "@/lib/api/client";

const CODE_MESSAGES: Record<string, string> = {
  ALREADY_DECIDED:
    "Keputusan untuk temuan ini sudah tercatat dengan nilai berbeda. Muat ulang keadaan terbaru.",
  ALREADY_SENT: "Paket final sudah terkirim; tidak perlu dikirim ulang.",
  APPROVAL_NOT_PENDING:
    "Persetujuan Final tidak sedang menunggu keputusan. Muat ulang keadaan terbaru.",
  APPROVAL_REQUIRED:
    "Persetujuan Final belum lengkap. Selesaikan keputusan sebelum mengirim ulang paket.",
  RUN_NOT_ACTIVE:
    "Paket hanya dapat dikirim ulang saat pemeriksaan berstatus gagal. Muat ulang keadaan terbaru.",
  DUPLICATE_DOCUMENT: "Berkas yang sama sudah pernah diunggah.",
  FILE_TOO_LARGE: "Berkas melebihi batas ukuran unggahan.",
  FILE_UNREADABLE: "Berkas PDF pengesahan tidak dapat dibaca.",
  FORBIDDEN: "Tindakan ini hanya dapat dilakukan oleh pemilik proyek.",
  IDEMPOTENCY_CONFLICT:
    "Permintaan dengan kunci yang sama sudah dikirim dengan isi berbeda. Muat ulang lalu coba lagi.",
  INCOMPLETE_APPROVAL:
    "Masih ada temuan yang belum diputuskan. Lengkapi setiap temuan sebelum menyimpan Persetujuan Final.",
  NOT_FOUND: "Data pemeriksaan atau proyek tidak ditemukan.",
  POLICY_VIOLATION:
    "Suntingan tidak memenuhi aksi revisi yang diizinkan. Periksa nilai dan batasnya.",
  UNAUTHENTICATED:
    "Sesi Anda belum masuk atau sudah berakhir. Silakan masuk kembali.",
  UNSUPPORTED_MEDIA_TYPE: "Format berkas tidak didukung. Gunakan PDF.",
  VALIDATION_ERROR:
    "Isian keputusan belum valid. Periksa kembali catatan dan pilihan suntingan.",
};

const STATUS_FALLBACKS: Record<number, string> = {
  401: "Sesi Anda belum masuk atau sudah berakhir. Silakan masuk kembali.",
  403: "Tindakan ini hanya dapat dilakukan oleh pemilik proyek.",
  404: "Data pemeriksaan atau proyek tidak ditemukan.",
  409: "Keadaan Persetujuan Final di server sudah berubah. Muat ulang lalu periksa kembali.",
  422:
    "Data yang dikirim tidak memenuhi aturan revisi atau validasi server. Periksa kembali isian.",
};

/** Menerjemahkan galat API menjadi pesan yang dapat ditindaklanjuti pengguna. */
export function approvalErrorMessage(
  error: unknown,
  fallback: string,
): string {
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

/** Menerjemahkan galat kirim ulang paket tanpa mengaburkan status Persetujuan Final. */
export function retrySendErrorMessage(error: unknown): string {
  if (
    error instanceof ApiError &&
    error.status === 404 &&
    error.code === "INTERNAL"
  ) {
    return "Fitur kirim ulang paket belum tersedia di server. Keputusan Persetujuan Final tetap tersimpan.";
  }
  return approvalErrorMessage(
    error,
    "Paket final gagal dikirim ulang. Keputusan Persetujuan Final tetap tersimpan; coba lagi beberapa saat lagi.",
  );
}
