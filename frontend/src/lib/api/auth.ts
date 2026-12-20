import { apiFetch } from "@/lib/api/client";
import type { AuthPayload, AuthUser } from "@/lib/api/types";
import { saveAccessToken } from "@/lib/auth/token";

interface CurrentUserEnvelope {
  user: AuthUser;
}

export interface LoginInput {
  email: string;
  password: string;
}

export interface RegisterInput {
  email: string;
  password: string;
  full_name: string;
  institution?: string;
}

export interface ResetRequestInput {
  email: string;
}

export interface ResetConfirmInput {
  token: string;
  new_password: string;
}

export interface ResetRequestResponse {
  status: "accepted";
}

/** Mengambil profil pemilik token untuk menentukan peran di layar persetujuan. */
export async function getCurrentUser(): Promise<AuthUser> {
  const envelope = await apiFetch<CurrentUserEnvelope>("/auth/me");
  return envelope.user;
}

function handleAuthResponse(payload: AuthPayload): AuthPayload {
  saveAccessToken(payload.access_token, payload.expires_in);
  return payload;
}

export async function login(input: LoginInput): Promise<AuthPayload> {
  const payload = await apiFetch<AuthPayload>("/auth/login", {
    body: JSON.stringify({
      email: input.email.trim().toLowerCase(),
      password: input.password,
    }),
    method: "POST",
  });
  return handleAuthResponse(payload);
}

export async function register(input: RegisterInput): Promise<AuthPayload> {
  const payload = await apiFetch<AuthPayload>("/auth/register", {
    body: JSON.stringify({
      email: input.email.trim().toLowerCase(),
      full_name: input.full_name.trim(),
      institution: input.institution?.trim() || undefined,
      password: input.password,
    }),
    method: "POST",
  });
  return handleAuthResponse(payload);
}

export async function requestPasswordReset(
  input: ResetRequestInput,
): Promise<ResetRequestResponse> {
  return apiFetch<ResetRequestResponse>("/auth/password-reset/request", {
    body: JSON.stringify({ email: input.email.trim().toLowerCase() }),
    method: "POST",
  });
}

export async function confirmPasswordReset(
  input: ResetConfirmInput,
): Promise<void> {
  await apiFetch<void>("/auth/password-reset/confirm", {
    body: JSON.stringify({
      new_password: input.new_password,
      token: input.token,
    }),
    method: "POST",
  });
}

/** Menghapus akun pengguna yang sedang login dari basis data. */
export async function deleteCurrentUser(): Promise<void> {
  await apiFetch<void>("/auth/me", {
    method: "DELETE",
  });
}
