export const ACCESS_TOKEN_KEY = "telisik.access_token";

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

export function saveAccessToken(
  token: string,
  storage: TokenStorage | null = defaultStorage(),
): void {
  storage?.setItem(ACCESS_TOKEN_KEY, token);
}

export function clearAccessToken(
  storage: TokenStorage | null = defaultStorage(),
): void {
  storage?.removeItem(ACCESS_TOKEN_KEY);
}
