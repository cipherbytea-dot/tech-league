"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { LandingLogo } from "@/components/landing/LandingLogo";
import {
  LANDING_MOBILE_DRAWER_ID,
  LandingMobileDrawer,
} from "@/components/landing/LandingMobileDrawer";
import { LANDING_NAV } from "@/lib/landing/content";

const SCROLL_THRESHOLD = 12;

export function LandingHeader() {
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    function handleScroll() {
      setScrolled(window.scrollY > SCROLL_THRESHOLD);
    }
    handleScroll();
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  useEffect(() => {
    if (!menuOpen) {
      return;
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setMenuOpen(false);
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [menuOpen]);

  function closeMenu() {
    setMenuOpen(false);
  }

  return (
    <header
      className={`sticky top-0 z-50 h-[68px] border-b transition-colors duration-200 md:h-[78px] ${
        scrolled
          ? "border-landing-line bg-white/90 backdrop-blur-md"
          : "border-transparent bg-white/95"
      }`}
    >
      <div className="mx-auto flex h-full max-w-[1200px] items-center justify-between gap-4 px-5 md:gap-6 md:px-7 lg:px-8">
        <Link
          aria-label="TELISIK Beranda"
          className="inline-flex shrink-0 items-center gap-2 font-landing-display text-xl font-extrabold leading-none tracking-[-0.03em] text-landing-ink md:gap-2.5 md:text-[22px] lg:text-2xl"
          href="/"
        >
          <LandingLogo className="size-8 md:size-9 lg:size-10" />
          <span>TELISIK</span>
        </Link>

        <nav
          aria-label="Navigasi utama"
          className="hidden items-center gap-5 md:flex lg:gap-8"
        >
          {LANDING_NAV.map((item) => (
            <a
              className="whitespace-nowrap text-sm font-medium text-landing-muted transition-colors hover:text-landing-ink"
              href={item.href}
              key={item.href}
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-2.5 md:gap-5">
          <Link
            className="hidden whitespace-nowrap text-sm font-medium text-landing-muted transition-colors hover:text-landing-ink md:inline"
            href="/login?next=%2Fberanda"
          >
            Masuk
          </Link>
          <Link
            className="inline-flex items-center justify-center whitespace-nowrap rounded-md bg-landing-cobalt px-3.5 py-[9px] text-sm font-semibold text-white transition-colors duration-200 hover:bg-landing-cobalt-hover active:translate-y-px md:px-5 md:py-[11px]"
            href="/daftar"
          >
            Buat akun
          </Link>
          <button
            aria-controls={LANDING_MOBILE_DRAWER_ID}
            aria-expanded={menuOpen}
            aria-label={menuOpen ? "Tutup menu navigasi" : "Buka menu navigasi"}
            className="inline-flex size-[38px] items-center justify-center rounded-md border border-landing-line text-landing-ink transition-colors hover:bg-landing-surface md:hidden"
            onClick={() => setMenuOpen((open) => !open)}
            type="button"
          >
            <svg
              aria-hidden="true"
              fill="none"
              height="20"
              stroke="currentColor"
              strokeLinecap="round"
              strokeWidth="2"
              viewBox="0 0 24 24"
              width="20"
            >
              <line x1="4" x2="20" y1="7" y2="7" />
              <line x1="4" x2="20" y1="12" y2="12" />
              <line x1="4" x2="20" y1="17" y2="17" />
            </svg>
          </button>
        </div>
      </div>

      {menuOpen ? <LandingMobileDrawer onClose={closeMenu} /> : null}
    </header>
  );
}
