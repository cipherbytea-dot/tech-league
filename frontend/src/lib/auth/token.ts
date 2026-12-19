export const ACCESS_TOKEN_KEY = "telisik.access_token";
export const TOKEN_EXPIRY_KEY = "telisik.token_expiry";
export const ACCESS_TOKEN_TTL_SECONDS = 3600;

export interface TokenStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

function defaultStorage(): TokenStorage | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage;
}

/** Membaca token akses dari penyimpanan lokal; aman saat SSR. */
export function readAccessToken(
  storage: TokenStorage | null = defaultStorage(),
): string | null {
  if (!storage) {
    return null;
  }
  const token = storage.getItem(ACCESS_TOKEN_KEY);
  return token && token.trim().length > 0 ? token : null;
}

/** Menyimpan token beserta waktu kedaluwarsa bergeser. */
export function saveAccessToken(
  token: string,
  expiresIn: number = ACCESS_TOKEN_TTL_SECONDS,
  storage: TokenStorage | null = defaultStorage(),
): void {
  if (!storage) {
    return;
  }
  const ttlSeconds =
    Number.isFinite(expiresIn) && expiresIn > 0
      ? expiresIn
      : ACCESS_TOKEN_TTL_SECONDS;
  storage.setItem(ACCESS_TOKEN_KEY, token);
  storage.setItem(
    TOKEN_EXPIRY_KEY,
    String(Date.now() + ttlSeconds * 1000),
  );
}

export function clearAccessToken(
  storage: TokenStorage | null = defaultStorage(),
): void {
  storage?.removeItem(ACCESS_TOKEN_KEY);
  storage?.removeItem(TOKEN_EXPIRY_KEY);
}

export function getTokenExpiry(
  storage: TokenStorage | null = defaultStorage(),
): number | null {
  if (!storage) {
    return null;
  }
  const raw = storage.getItem(TOKEN_EXPIRY_KEY);
  if (!raw) {
    return null;
  }
  const expiry = Number(raw);
  return Number.isFinite(expiry) && expiry > 0 ? expiry : null;
}

/** Token dianggap valid hanya bila ada dan belum melewati waktu kedaluwarsa. */
export function isTokenValid(
  storage: TokenStorage | null = defaultStorage(),
): boolean {
  if (!storage || !readAccessToken(storage)) {
    return false;
  }
  const expiry = getTokenExpiry(storage);
  return expiry !== null && Date.now() < expiry;
}
