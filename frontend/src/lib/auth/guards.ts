export const LANDING_PATH = "/";
export const APP_HOME_PATH = "/beranda";

export const AUTH_ROUTE_PREFIXES = [
  "/login",
  "/daftar",
  "/lupa-sandi",
  "/reset-sandi",
] as const;

const PROTECTED_PREFIXES = [
  APP_HOME_PATH,
  "/projects",
  "/ruang-kerja",
  "/pemeriksaan",
  "/persetujuan",
  "/riwayat",
] as const;

function matchesPrefix(pathname: string, prefix: string): boolean {
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

export function isPublicLanding(pathname: string): boolean {
  return pathname === LANDING_PATH;
}

export function isAuthRoute(pathname: string): boolean {
  return AUTH_ROUTE_PREFIXES.some((prefix) => matchesPrefix(pathname, prefix));
}

/** Rute proyek dan turunannya membutuhkan sesi masuk. */
export function isProtectedRoute(pathname: string): boolean {
  return PROTECTED_PREFIXES.some((prefix) => matchesPrefix(pathname, prefix));
}

export function isDemoMode(): boolean {
  return process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";
}

/**
 * Mode demo sintetis hanya berlaku tanpa sesi valid. Pengguna yang sudah masuk
 * selalu memakai data API, bahkan saat `NEXT_PUBLIC_TRACKING_DEMO=1`.
 */
export function resolveDemoMode(envDemo: boolean, hasSession: boolean): boolean {
  return envDemo && !hasSession;
}

/** Dasbor dan rute proyek membutuhkan sesi masuk; landing publik terbuka. */
export function requiresAuth(pathname: string): boolean {
  return isProtectedRoute(pathname);
}

/** Pengguna bersesi yang membuka landing langsung diarahkan ke dasbor. */
export function landingRedirectForSession(
  pathname: string,
  hasSession: boolean,
): string | null {
  return isPublicLanding(pathname) && hasSession ? APP_HOME_PATH : null;
}

/** Menolak tujuan eksternal atau protocol-relative agar tidak open redirect. */
export function safeNextPath(next: string | null | undefined): string {
  if (!next) {
    return APP_HOME_PATH;
  }
  const trimmed = next.trim();
  if (
    !trimmed.startsWith("/") ||
    trimmed.startsWith("//") ||
    trimmed.includes("\\")
  ) {
    return APP_HOME_PATH;
  }
  if (trimmed === LANDING_PATH) {
    return APP_HOME_PATH;
  }
  return trimmed;
}

export function loginHrefFor(nextPath: string): string {
  return `/login?next=${encodeURIComponent(nextPath)}`;
}

export function unauthRedirect(
  pathname: string,
  search: string,
  options: { hasToken: boolean },
): string | null {
  if (options.hasToken || !requiresAuth(pathname)) {
    return null;
  }
  const normalizedSearch =
    search && !search.startsWith("?") ? `?${search}` : search;
  return loginHrefFor(`${pathname}${normalizedSearch}`);
}

/** Validasi cookie sesi yang dibaca middleware server. */
export function hasValidSessionCookie(
  options: { token?: string | null; expiry?: string | null; now?: number },
): boolean {
  const token = options.token?.trim();
  if (!token) {
    return false;
  }
  const expiry = Number(options.expiry ?? "0");
  const now = options.now ?? Date.now();
  return Number.isFinite(expiry) && expiry > now;
}
