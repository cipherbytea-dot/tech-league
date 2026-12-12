import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Next 16 menulis berkas AGENTS.md berisi instruksi bawaan untuk agen AI.
  // Proyek ini sudah punya AGENTS.md sendiri di root repositori, jadi kedua
  // penulisan otomatis itu dimatikan agar tidak ada dua sumber aturan.
  agentRules: false,
  experimental: {
    agentUpgrade: false,
  },
  reactStrictMode: true,
};

export default nextConfig;
