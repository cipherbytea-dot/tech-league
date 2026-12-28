import type { Metadata } from "next";

import { LandingPage } from "@/components/landing/LandingPage";

export const metadata: Metadata = {
  title: {
    absolute: "Telisik — Periksa proposal sebelum dikirim",
  },
  description:
    "Telisik mengukur format proposal dari berkas, memeriksa kepatuhan panduan dan konsistensi angka, lalu memverifikasi daftar pustaka ke Crossref, OpenAlex, dan DOAJ.",
};

export default function HomePage() {
  return <LandingPage />;
}
