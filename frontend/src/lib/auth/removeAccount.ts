import { deleteCurrentUser, getCurrentUser } from "@/lib/api/auth";
import { ApiError } from "@/lib/api/client";
import type { AuthUser } from "@/lib/api/types";
import { clearAccessToken, isTokenValid } from "@/lib/auth/token";

import { removeRegisteredAccount } from "./demoAccounts";

export interface RemoveAccountDependencies {
  getCurrentUser: () => Promise<AuthUser>;
  deleteCurrentUser: () => Promise<void>;
  hasActiveSession: () => boolean;
  clearAccessToken: () => void;
  removeRegisteredAccount: (email: string) => void;
}

export type RemoveAccountResult =
  | { status: "removed"; message: string; remoteDeleted: boolean }
  | { status: "failed"; message: string };

const DEFAULT_DEPENDENCIES: RemoveAccountDependencies = {
  clearAccessToken,
  deleteCurrentUser,
  getCurrentUser,
  hasActiveSession: isTokenValid,
  removeRegisteredAccount,
};

function normalizeEmail(email: string): string {
  return email.trim().toLowerCase();
}

function isUnauthenticated(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    (error.status === 401 || error.code === "UNAUTHENTICATED")
  );
}

function describeDeleteFailure(error: unknown): string {
  if (isUnauthenticated(error)) {
    return "Sesi sudah berakhir sebelum akun sempat dihapus. Masuk kembali lalu coba hapus akun.";
  }
  if (error instanceof ApiError) {
    const detail = error.message.trim();
    if (detail) {
      return `Server gagal menghapus akun: ${detail} Sesi dan daftar akun di peramban dipertahankan.`;
    }
  }
  if (error instanceof TypeError) {
    return "Tidak dapat menghubungi server. Sesi dan daftar akun di peramban dipertahankan; periksa koneksi lalu coba lagi.";
  }
  return "Akun gagal dihapus. Sesi dan daftar akun di peramban dipertahankan; coba lagi.";
}

function removedLocally(message: string): RemoveAccountResult {
  return { message, remoteDeleted: false, status: "removed" };
}

function failed(message: string): RemoveAccountResult {
  return { message, status: "failed" };
}

/**
 * Menghapus akun terdaftar di peramban. Bila akun sedang menjadi sesi aktif,
 * penghapusan server dijalankan lebih dulu dan kegagalannya tidak membersihkan
 * token maupun entri lokal.
 */
export async function removeLoginAccount(
  email: string,
  dependencies: RemoveAccountDependencies = DEFAULT_DEPENDENCIES,
): Promise<RemoveAccountResult> {
  const target = normalizeEmail(email);
  if (!dependencies.hasActiveSession()) {
    dependencies.removeRegisteredAccount(target);
    return removedLocally("Akun dihapus dari daftar di peramban ini.");
  }

  let current: AuthUser;
  try {
    current = await dependencies.getCurrentUser();
  } catch (error) {
    if (!isUnauthenticated(error)) {
      return failed(
        "Sesi aktif belum dapat diverifikasi. Akun belum dihapus dari daftar di peramban ini; periksa koneksi lalu coba lagi.",
      );
    }
    dependencies.removeRegisteredAccount(target);
    return removedLocally(
      "Sesi sudah berakhir; akun dihapus dari daftar di peramban ini.",
    );
  }

  if (normalizeEmail(current.email) !== target) {
    dependencies.removeRegisteredAccount(target);
    return removedLocally("Akun dihapus dari daftar di peramban ini.");
  }

  try {
    await dependencies.deleteCurrentUser();
  } catch (error) {
    return failed(describeDeleteFailure(error));
  }

  dependencies.clearAccessToken();
  dependencies.removeRegisteredAccount(target);
  return {
    message: "Akun dan sesi aktif dihapus dari server serta peramban ini.",
    remoteDeleted: true,
    status: "removed",
  };
}
