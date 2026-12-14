"use client";

import { useState } from "react";

import { IconClose, IconMenu } from "@/components/icons";
import { Brand } from "@/components/layout/Brand";
import { MainNav } from "@/components/layout/MainNav";
import { UserChip } from "@/components/layout/UserChip";

export function AppHeader() {
  const [menuOpen, setMenuOpen] = useState(false);
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return (
    <header className="border-b border-outline-variant bg-white">
      <div className="mx-auto flex h-16 max-w-[1280px] items-center px-page-margin">
        <Brand />
        <div className="mx-auto hidden lg:block">
          <MainNav />
        </div>
        <div className="hidden lg:block">
          <UserChip demo={demo} />
        </div>
        <button
          aria-controls="mobile-navigation"
          aria-expanded={menuOpen}
          aria-label={menuOpen ? "Tutup navigasi" : "Buka navigasi"}
          className="ml-auto rounded-md border border-outline-variant p-2 lg:hidden"
          onClick={() => setMenuOpen((open) => !open)}
          type="button"
        >
          {menuOpen ? (
            <IconClose className="size-5" />
          ) : (
            <IconMenu className="size-5" />
          )}
        </button>
      </div>
      {menuOpen ? (
        <div
          className="border-t border-outline-variant bg-white lg:hidden"
          id="mobile-navigation"
          onClick={() => setMenuOpen(false)}
        >
          <MainNav variant="mobile" />
          <div className="border-t border-outline-variant px-page-margin py-gutter-md">
            <UserChip demo={demo} />
          </div>
        </div>
      ) : null}
    </header>
  );
}
