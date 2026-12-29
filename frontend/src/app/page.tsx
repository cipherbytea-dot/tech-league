import type { Metadata } from "next";

import { LandingPage } from "@/components/landing/LandingPage";

export const metadata: Metadata = {
  title: {
    absolute: "TELISIK — Pemeriksaan Proposal Akademik Sebelum Dikirim",
  },
  description:
    "Telisik mengukur format Word atau PDF, menguji kepatuhan panduan dan konsistensi angka, lalu memverifikasi daftar pustaka ke Crossref, OpenAlex, dan DOAJ.",
};

export default function HomePage() {
  return <LandingPage />;
}
