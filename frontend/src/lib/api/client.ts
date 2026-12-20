import { isAuthRoute, loginHrefFor } from "@/lib/auth/guards";
import {
  ACCESS_TOKEN_TTL_SECONDS,
  clearAccessToken,
  readAccessToken,
  saveAccessToken,
} from "@/lib/auth/token";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;
  readonly details: Record<string, unknown> | null;

  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string | null = null,
    details: Record<string, unknown> | null = null,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.details = details;
  }
}

interface ErrorEnvelope {
  error?: {
    code?: unknown;
    message?: unknown;
    details?: unknown;
    request_id?: unknown;
  };
}

const REFRESHED_TOKEN_HEADER = "X-Refreshed-Token";

export function getApiBaseUrl(): string {
  return (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/+$/, "");
}

export function getAccessToken(): string | null {
  return readAccessToken();
}

export function getAuthorizationHeaders(): HeadersInit {
  const token = getAccessToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function toApiError(response: Response): Promise<ApiError> {
  let body: ErrorEnvelope | null = null;
  try {
    body = (await response.json()) as ErrorEnvelope;
  } catch {
    body = null;
  }

  const code =
    typeof body?.error?.code === "string" ? body.error.code : "INTERNAL";
  const message =
    typeof body?.error?.message === "string"
      ? body.error.message
      : "Permintaan ke server gagal.";
  const requestId =
    typeof body?.error?.request_id === "string"
      ? body.error.request_id
      : null;
  const details =
    body?.error?.details && typeof body.error.details === "object"
      ? (body.error.details as Record<string, unknown>)
      : null;

  return new ApiError(response.status, code, message, requestId, details);
}

/** Simpan token geser yang dikirim backend lewat header respons. */
export function applyRefreshedToken(response: Response): void {
  const token = response.headers.get(REFRESHED_TOKEN_HEADER);
  if (token) {
    saveAccessToken(token, ACCESS_TOKEN_TTL_SECONDS);
  }
}

/** Bersihkan sesi kedaluwarsa lalu arahkan pengguna ke halaman masuk. */
export function handleSessionExpired(): void {
  clearAccessToken();
  if (typeof window === "undefined") {
    return;
  }
  const { pathname, search } = window.location;
  if (isAuthRoute(pathname)) {
    return;
  }
  window.location.assign(loginHrefFor(`${pathname}${search}`));
}

async function throwApiError(response: Response): Promise<never> {
  const error = await toApiError(response);
  if (response.status === 401 && error.code === "UNAUTHENTICATED") {
    handleSessionExpired();
  }
  throw error;
}

interface ApiFetchInit extends RequestInit {
  /** Lewati header Authorization (untuk endpoint publik). */
  skipAuth?: boolean;
}

function buildHeaders(init: ApiFetchInit): Headers {
  const headers = new Headers(init.headers);
  const isFormData =
    typeof FormData !== "undefined" && init.body instanceof FormData;
  if (init.body && !isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (!init.skipAuth) {
    for (const [name, value] of Object.entries(getAuthorizationHeaders())) {
      headers.set(name, value);
    }
  }
  return headers;
}

export async function apiFetch<T>(
  path: string,
  init: ApiFetchInit = {},
): Promise<T> {
  const baseUrl = getApiBaseUrl();
  if (!baseUrl) {
    throw new ApiError(
      0,
      "API_NOT_CONFIGURED",
      "NEXT_PUBLIC_API_URL belum diisi. Panel pelacakan membutuhkan alamat backend.",
    );
  }

  const response = await fetch(`${baseUrl}/api/v1${path}`, {
    ...init,
    cache: "no-store",
    headers: buildHeaders(init),
  });

  if (!response.ok) {
    await throwApiError(response);
  }
  applyRefreshedToken(response);

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

/** Ambil respons mentah ber-autentikasi untuk unduhan berkas (blob). */
export async function apiFetchBlob(
  path: string,
  init: ApiFetchInit = {},
): Promise<Response> {
  const baseUrl = getApiBaseUrl();
  if (!baseUrl) {
    throw new ApiError(
      0,
      "API_NOT_CONFIGURED",
      "NEXT_PUBLIC_API_URL belum diisi. Panel pelacakan membutuhkan alamat backend.",
    );
  }
  const response = await fetch(`${baseUrl}/api/v1${path}`, {
    ...init,
    cache: "no-store",
    headers: buildHeaders(init),
  });
  if (!response.ok) {
    await throwApiError(response);
  }
  applyRefreshedToken(response);
  return response;
}
