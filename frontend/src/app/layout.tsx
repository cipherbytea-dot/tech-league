import type { Metadata } from "next";
import {
  Inter,
  PT_Sans,
  PT_Serif,
  Plus_Jakarta_Sans,
  Spline_Sans_Mono,
} from "next/font/google";

import { AppFrame } from "@/components/layout/AppFrame";

import "./globals.css";

const inter = Inter({
  display: "swap",
  subsets: ["latin"],
  variable: "--font-inter",
});

const plusJakartaSans = Plus_Jakarta_Sans({
  display: "swap",
  subsets: ["latin"],
  variable: "--font-plus-jakarta",
});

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
    "Telisik memeriksa kepatuhan proposal proposal dan memverifikasi daftar pustaka ke sumber metadata terbuka.",
  title: {
    default: "Telisik — Cek Proposal",
    template: "%s · Telisik",
  },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="id">
      <body
        className={`${inter.variable} ${plusJakartaSans.variable} ${ptSans.variable} ${ptSerif.variable} ${splineSansMono.variable} flex min-h-screen flex-col bg-surface text-on-surface`}
      >
        <AppFrame>{children}</AppFrame>
      </body>
    </html>
  );
}
