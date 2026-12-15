"use client";

import { IconMenu } from "@/components/icons";
import { Brand } from "@/components/layout/Brand";

interface AppHeaderProps {
  menuOpen: boolean;
  onOpenMenu: () => void;
}

export function AppHeader({ menuOpen, onOpenMenu }: AppHeaderProps) {
  return (
    <header className="border-b border-outline-variant bg-surface-container-lowest lg:hidden">
      <div className="flex h-16 items-center px-page-margin">
        <Brand />
        <button
          aria-controls="app-sidebar-mobile"
          aria-expanded={menuOpen}
          aria-label="Buka navigasi"
          className="ml-auto rounded-md border border-outline-variant p-2 text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low hover:text-on-surface"
          onClick={onOpenMenu}
          type="button"
        >
          <IconMenu className="size-5" />
        </button>
      </div>
    </header>
  );
}
