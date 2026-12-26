export interface SecurityHeader {
  key: string;
  value: string;
}

export interface SecurityHeaderOptions {
  production: boolean;
  apiUrl?: string | null;
}

const QR_CODE_ORIGIN = "https://api.qrserver.com";
const HSTS_MAX_AGE_SECONDS = 31_536_000;

function apiOriginOf(raw: string | null | undefined): string | null {
  const value = raw?.trim();
  if (!value) {
    return null;
  }
  try {
    const url = new URL(value);
    if (url.protocol !== "http:" && url.protocol !== "https:") {
      return null;
    }
    return url.origin;
  } catch {
    return null;
  }
}

function contentSecurityPolicy({
  production,
  apiUrl,
}: SecurityHeaderOptions): string {
  const apiOrigin = apiOriginOf(apiUrl);
  const connectSources = ["'self'", ...(apiOrigin ? [apiOrigin] : [])];
  if (!production) {
    connectSources.push("ws:", "wss:");
  }
  const scriptSources = ["'self'", "'unsafe-inline'"];
  if (!production) {
    scriptSources.push("'unsafe-eval'");
  }
  const directives = [
    "default-src 'self'",
    `script-src ${scriptSources.join(" ")}`,
    "style-src 'self' 'unsafe-inline'",
    `img-src 'self' data: blob: ${QR_CODE_ORIGIN}`,
    "font-src 'self' data:",
    `connect-src ${connectSources.join(" ")}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "frame-src 'none'",
    "manifest-src 'self'",
  ];
  if (production) {
    directives.push("upgrade-insecure-requests");
  }
  return directives.join("; ");
}

/** Menyusun header keamanan respons untuk varian produksi atau pengembangan. */
export function buildSecurityHeaders(
  options: SecurityHeaderOptions,
): SecurityHeader[] {
  const headers: SecurityHeader[] = [
    {
      key: "Content-Security-Policy",
      value: contentSecurityPolicy(options),
    },
    { key: "X-Content-Type-Options", value: "nosniff" },
    { key: "X-Frame-Options", value: "DENY" },
    {
      key: "Referrer-Policy",
      value: "strict-origin-when-cross-origin",
    },
    {
      key: "Permissions-Policy",
      value: "camera=(), microphone=(), geolocation=(), payment=()",
    },
    { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
    { key: "Cross-Origin-Resource-Policy", value: "same-origin" },
    { key: "X-DNS-Prefetch-Control", value: "off" },
    {
      key: "X-Permitted-Cross-Domain-Policies",
      value: "none",
    },
  ];
  if (options.production) {
    headers.push({
      key: "Strict-Transport-Security",
      value: `max-age=${HSTS_MAX_AGE_SECONDS}; includeSubDomains`,
    });
  }
  return headers;
}
