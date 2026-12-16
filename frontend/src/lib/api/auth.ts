import { apiFetch } from "@/lib/api/client";
import type { AuthUser } from "@/lib/api/types";

interface CurrentUserEnvelope {
  user: AuthUser;
}

/** Mengambil profil pemilik token untuk menentukan peran di layar persetujuan. */
export async function getCurrentUser(): Promise<AuthUser> {
  const envelope = await apiFetch<CurrentUserEnvelope>("/auth/me");
  return envelope.user;
}
