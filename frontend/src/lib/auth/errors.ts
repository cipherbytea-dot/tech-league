import { ApiError } from "@/lib/api/client";

const CODE_MESSAGES: Record<string, string> = {
  EMAIL_TAKEN: "Surel sudah terdaftar. Silakan masuk.",
  NAME_TAKEN: "Nama pengguna sudah digunakan. Silakan gunakan nama lain.",
  INVALID_CREDENTIALS: "Surel atau kata sandi salah.",
  INVALID_RESET_TOKEN:
    "Tautan pemulihan tidak valid atau sudah kedaluwarsa. Minta tautan baru.",
  RATE_LIMITED: "Terlalu banyak percobaan masuk. Coba lagi sebentar.",
  UNAUTHENTICATED:
    "Sesi Anda belum masuk atau sudah berakhir. Silakan masuk kembali.",
};

const STATUS_FALLBACKS: Record<number, string> = {
  400: "Isian belum valid. Periksa kembali data Anda.",
  401: "Surel atau kata sandi salah.",
  409: "Surel sudah terdaftar. Silakan masuk.",
  429: "Terlalu banyak percobaan masuk. Coba lagi sebentar.",
};

/** Menerjemahkan galat API autentikasi menjadi pesan yang dapat ditindaklanjuti. */
export function describeAuthError(error: unknown, fallback: string): string {
  if (error instanceof ApiError) {
    const mapped = CODE_MESSAGES[error.code];
    if (mapped) {
      return mapped;
    }
    if (error.code === "VALIDATION_ERROR") {
      return error.message || STATUS_FALLBACKS[400] || fallback;
    }
    return STATUS_FALLBACKS[error.status] ?? (error.message || fallback);
  }
  if (error instanceof TypeError) {
    return "Tidak dapat menghubungi server. Periksa koneksi lalu coba lagi.";
  }
  return fallback;
}

/** Membaca `retry_after_seconds` dari galat 429 untuk hitung mundur. */
export function rateLimitSeconds(error: unknown): number {
  if (!(error instanceof ApiError) || error.code !== "RATE_LIMITED") {
    return 0;
  }
  const raw = error.details?.retry_after_seconds;
  if (typeof raw !== "number" || !Number.isFinite(raw) || raw <= 0) {
    return 0;
  }
  return Math.ceil(raw);
}
