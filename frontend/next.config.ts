import type { NextConfig } from "next";

import { buildSecurityHeaders } from "./src/lib/security/headers";

const securityHeaders = buildSecurityHeaders({
  apiUrl: process.env.NEXT_PUBLIC_API_URL,
  production: process.env.NODE_ENV === "production",
});

const nextConfig: NextConfig = {
  // Next 16 menulis berkas AGENTS.md berisi instruksi bawaan untuk agen AI.
  // Proyek ini sudah punya AGENTS.md sendiri di root repositori, jadi kedua
  // penulisan otomatis itu dimatikan agar tidak ada dua sumber aturan.
  agentRules: false,
  experimental: {
    agentUpgrade: false,
  },
  async headers() {
    return [
      {
        headers: securityHeaders,
        source: "/:path*",
      },
    ];
  },
  poweredByHeader: false,
  reactStrictMode: true,
};

export default nextConfig;
