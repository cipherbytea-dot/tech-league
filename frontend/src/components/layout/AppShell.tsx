"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AppFooter } from "@/components/layout/AppFooter";
import { AppHeader } from "@/components/layout/AppHeader";
import { AppSidebar } from "@/components/layout/AppSidebar";
import {
  readSidebarCollapsed,
  writeSidebarCollapsed,
} from "@/lib/layout/sidebar";

interface AppShellProps {
  children: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const openerRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    // localStorage hanya ada setelah mount; render pertama SSR harus terbuka
    // agar markup server dan klien sama sebelum pilihan pengguna dibaca.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setCollapsed(readSidebarCollapsed(window.localStorage));
  }, []);

  const toggleCollapsed = useCallback(() => {
    setCollapsed((current) => {
      const next = !current;
      writeSidebarCollapsed(window.localStorage, next);
      return next;
    });
  }, []);

  const openMenu = useCallback(() => {
    openerRef.current =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    setMobileOpen(true);
  }, []);

  const closeMenu = useCallback(() => {
    setMobileOpen(false);
  }, []);

  useEffect(() => {
    if (mobileOpen) {
      return;
    }
    const opener = openerRef.current;
    if (opener) {
      openerRef.current = null;
      opener.focus();
    }
  }, [mobileOpen]);

  useEffect(() => {
    if (!mobileOpen) {
      return;
    }

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        closeMenu();
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [closeMenu, mobileOpen]);

  return (
    <>
      <a
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-md focus:bg-primary focus:px-4 focus:py-2 focus:text-label-lg focus:text-on-primary"
        href="#main-content"
      >
        Lewati ke konten
      </a>

      <AppSidebar
        collapsed={collapsed}
        mobileOpen={mobileOpen}
        onCloseMobile={closeMenu}
        onToggleCollapsed={toggleCollapsed}
      />

      <button
        aria-hidden={!mobileOpen}
        aria-label="Tutup navigasi"
        className={[
          "fixed inset-0 z-30 bg-on-background/40 transition-opacity duration-200 ease-out motion-reduce:transition-none lg:hidden",
          mobileOpen
            ? "opacity-100"
            : "pointer-events-none opacity-0",
        ].join(" ")}
        onClick={closeMenu}
        tabIndex={mobileOpen ? 0 : -1}
        type="button"
      />

      <div
        className={[
          "flex min-h-screen flex-col transition-[padding-left] duration-200 ease-[cubic-bezier(0.2,0,0,1)] motion-reduce:transition-none",
          collapsed
            ? "lg:pl-[var(--sidebar-collapsed-width)]"
            : "lg:pl-[var(--sidebar-width)]",
        ].join(" ")}
        inert={mobileOpen}
      >
        <AppHeader menuOpen={mobileOpen} onOpenMenu={openMenu} />
        <main className="flex-1" id="main-content">
          {children}
        </main>
        <AppFooter />
      </div>
    </>
  );
}
