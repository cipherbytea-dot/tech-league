"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { LandingHeaderActions } from "@/components/landing/LandingHeaderActions";
import { LandingLogo } from "@/components/landing/LandingLogo";
import { LandingMobileDrawer } from "@/components/landing/LandingMobileDrawer";
import { useHasValidSession } from "@/lib/auth/useHasValidSession";
import { LANDING_NAV } from "@/lib/landing/content";

const SCROLL_THRESHOLD = 12;

export function LandingHeader() {
  const hasSession = useHasValidSession();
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

        <LandingHeaderActions
          hasSession={hasSession}
          menuOpen={menuOpen}
          onToggleMenu={() => setMenuOpen((open) => !open)}
        />
      </div>

      {menuOpen ? (
        <LandingMobileDrawer hasSession={hasSession} onClose={closeMenu} />
      ) : null}
    </header>
  );
}
