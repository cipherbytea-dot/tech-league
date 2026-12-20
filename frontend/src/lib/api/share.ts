import { apiFetch } from "./client";

import type {
  ShareLinkCreateRequest,
  ShareLinkCreateResponse,
  ShareLinkListResponse,
  SharedProjectPayload,
} from "./types";

/** Membuat tautan baca-saja baru. Wajib `Idempotency-Key`. */
export async function createShareLink(
  projectId: string,
  body: ShareLinkCreateRequest,
  idempotencyKey: string,
): Promise<ShareLinkCreateResponse> {
  return apiFetch<ShareLinkCreateResponse>(
    `/projects/${projectId}/share-links`,
    {
      method: "POST",
      headers: { "Idempotency-Key": idempotencyKey },
      body: JSON.stringify(body),
    },
  );
}

/** Daftar tautan baca-saja milik proyek (tanpa token asli). */
export async function listShareLinks(
  projectId: string,
  params?: { limit?: number; offset?: number },
): Promise<ShareLinkListResponse> {
  const search = new URLSearchParams();
  if (params?.limit) search.set("limit", String(params.limit));
  if (params?.offset) search.set("offset", String(params.offset));
  const qs = search.toString() ? `?${search}` : "";
  return apiFetch<ShareLinkListResponse>(
    `/projects/${projectId}/share-links${qs}`,
    { method: "GET" },
  );
}

/** Mencabut tautan baca-saja. Hanya pemilik proyek. */
export async function revokeShareLink(
  shareLinkId: string,
): Promise<void> {
  await apiFetch<void>(`/share-links/${shareLinkId}`, {
    method: "DELETE",
  });
}

/** Membaca ringkasan proyek publik via tautan share (tanpa login). */
export async function getSharedProject(
  token: string,
): Promise<SharedProjectPayload> {
  return apiFetch<SharedProjectPayload>(`/share/${token}`, {
    method: "GET",
    // publik, tanpa autentikasi
    skipAuth: true,
  });
}
