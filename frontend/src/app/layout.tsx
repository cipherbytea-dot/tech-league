import type { Metadata } from "next";
import { PT_Sans, PT_Serif, Spline_Sans_Mono } from "next/font/google";

import { AppFooter } from "@/components/layout/AppFooter";
import { AppHeader } from "@/components/layout/AppHeader";

import "./globals.css";

const ptSans = PT_Sans({
  display: "swap",
  subsets: ["latin"],
  variable: "--font-pt-sans",
  weight: ["400", "700"],
});

const ptSerif = PT_Serif({
  display: "swap",
  subsets: ["latin"],
  variable: "--font-pt-serif",
  weight: ["400", "700"],
});

const splineSansMono = Spline_Sans_Mono({
  display: "swap",
  subsets: ["latin"],
  variable: "--font-spline-mono",
  weight: ["400", "500", "600"],
});

export const metadata: Metadata = {
  description:
    "Telisik memeriksa kepatuhan proposal hibah dan memverifikasi daftar pustaka ke sumber metadata terbuka.",
  title: {
    default: "Telisik — Cek Proposal Hibah",
    template: "%s · Telisik",
  },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="id">
      <body
        className={`${ptSans.variable} ${ptSerif.variable} ${splineSansMono.variable} flex min-h-screen flex-col bg-surface text-on-surface`}
      >
        <AppHeader />
        <main className="flex-1">{children}</main>
        <AppFooter />
      </body>
    </html>
  );
}
