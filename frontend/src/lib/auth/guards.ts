export const AUTH_ROUTE_PREFIXES = [
  "/login",
  "/daftar",
  "/lupa-sandi",
  "/reset-sandi",
] as const;

const PROTECTED_PREFIXES = [
  "/projects",
  "/ruang-kerja",
  "/pemeriksaan",
  "/persetujuan",
  "/riwayat",
] as const;

function matchesPrefix(pathname: string, prefix: string): boolean {
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

export function isAuthRoute(pathname: string): boolean {
  return AUTH_ROUTE_PREFIXES.some((prefix) => matchesPrefix(pathname, prefix));
}

/** Rute proyek dan turunannya membutuhkan sesi masuk, kecuali mode demo. */
export function isProtectedRoute(pathname: string): boolean {
  return PROTECTED_PREFIXES.some((prefix) => matchesPrefix(pathname, prefix));
}

export function isDemoMode(): boolean {
  return process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";
}

/** Beranda dan rute proyek membutuhkan sesi masuk, kecuali mode demo. */
export function requiresAuth(pathname: string): boolean {
  return pathname === "/" || isProtectedRoute(pathname);
}

/** Menolak tujuan eksternal atau protocol-relative agar tidak open redirect. */
export function safeNextPath(next: string | null | undefined): string {
  if (!next) {
    return "/";
  }
  const trimmed = next.trim();
  if (
    !trimmed.startsWith("/") ||
    trimmed.startsWith("//") ||
    trimmed.includes("\\")
  ) {
    return "/";
  }
  return trimmed;
}

export function loginHrefFor(nextPath: string): string {
  return `/login?next=${encodeURIComponent(nextPath)}`;
}

export function unauthRedirect(
  pathname: string,
  search: string,
  options: { hasToken: boolean; demo: boolean },
): string | null {
  if (options.demo || options.hasToken || !requiresAuth(pathname)) {
    return null;
  }
  const normalizedSearch =
    search && !search.startsWith("?") ? `?${search}` : search;
  return loginHrefFor(`${pathname}${normalizedSearch}`);
}
