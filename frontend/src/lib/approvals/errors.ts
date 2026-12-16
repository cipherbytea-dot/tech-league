import { ApiError } from "@/lib/api/client";

const CODE_MESSAGES: Record<string, string> = {
  ALREADY_DECIDED:
    "Keputusan untuk gerbang ini sudah tercatat dengan nilai berbeda. Muat ulang keadaan terbaru.",
  DUPLICATE_DOCUMENT: "Berkas yang sama sudah pernah diunggah.",
  ENDORSEMENT_REQUIRED:
    "Halaman pengesahan belum diunggah. Minta Pengusul melengkapinya sebelum Peninjau memutuskan.",
  FILE_TOO_LARGE: "Berkas melebihi batas ukuran unggahan.",
  FILE_UNREADABLE: "Berkas PDF pengesahan tidak dapat dibaca.",
  FORBIDDEN: "Tindakan ini hanya dapat dilakukan oleh peran yang berwenang.",
  GATE_NOT_PENDING:
    "Gerbang ini tidak sedang menunggu keputusan. Muat ulang keadaan terbaru.",
  INCOMPLETE_GATE1:
    "Masih ada temuan yang belum diputuskan. Lengkapi setiap temuan sebelum menyimpan persetujuan.",
  NOT_FOUND: "Data pemeriksaan atau proyek tidak ditemukan.",
  POLICY_VIOLATION:
    "Suntingan tidak memenuhi aksi revisi yang diizinkan. Periksa nilai dan batasnya.",
  REVIEWER_UNASSIGNED: "Peninjau belum ditugaskan untuk proyek ini.",
  REJECTION_REASON_REQUIRED: "Tuliskan alasan penolakan pengiriman.",
  UNAUTHENTICATED:
    "Sesi Anda belum masuk atau sudah berakhir. Silakan masuk kembali.",
  UNSUPPORTED_MEDIA_TYPE: "Format berkas tidak didukung. Gunakan PDF.",
  VALIDATION_ERROR:
    "Isian keputusan belum valid. Periksa kembali catatan dan pilihan suntingan.",
};

const STATUS_FALLBACKS: Record<number, string> = {
  401: "Sesi Anda belum masuk atau sudah berakhir. Silakan masuk kembali.",
  403: "Tindakan ini hanya dapat dilakukan oleh peran yang berwenang.",
  404: "Data pemeriksaan atau proyek tidak ditemukan.",
  409: "Keadaan gerbang di server sudah berubah. Muat ulang lalu periksa kembali.",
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
