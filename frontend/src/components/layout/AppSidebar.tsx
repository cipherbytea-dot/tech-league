"use client";

import { useRef } from "react";

import { IconChevronRight, IconClose } from "@/components/icons";
import { Brand } from "@/components/layout/Brand";
import { MainNav } from "@/components/layout/MainNav";
import { UserChip } from "@/components/layout/UserChip";
import { useDialogFocus } from "@/lib/history/useDialogFocus";

interface AppSidebarProps {
  collapsed: boolean;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  onToggleCollapsed: () => void;
}

const RAIL_BASE =
  "inset-y-0 left-0 z-40 flex-col border-r border-outline-variant bg-surface-container-lowest";

export function AppSidebar({
  collapsed,
  mobileOpen,
  onCloseMobile,
  onToggleCollapsed,
}: AppSidebarProps) {
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";
  const mobileDialogRef = useRef<HTMLElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  useDialogFocus(mobileDialogRef, closeRef, onCloseMobile, mobileOpen);

  return (
    <>
      <aside
        aria-label="Navigasi utama"
        className={[
          RAIL_BASE,
          "fixed hidden transition-[width] duration-200 ease-[cubic-bezier(0.2,0,0,1)] motion-reduce:transition-none lg:flex",
          collapsed
            ? "w-[var(--sidebar-collapsed-width)]"
            : "w-[var(--sidebar-width)]",
        ].join(" ")}
        id="app-sidebar"
      >
        <div
          className={[
            "flex h-16 shrink-0 items-center border-b border-outline-variant",
            collapsed ? "justify-center px-2" : "px-4",
          ].join(" ")}
        >
          <Brand compact={collapsed} />
        </div>

        <div className="flex-1 overflow-y-auto overflow-x-hidden px-3 py-4">
          <MainNav collapsed={collapsed} />
        </div>

        <div className="shrink-0 border-t border-outline-variant p-3">
          <UserChip compact={collapsed} demo={demo} />
        </div>

        <button
          aria-controls="app-sidebar"
          aria-expanded={!collapsed}
          aria-label={collapsed ? "Lebarkan navigasi" : "Susutkan navigasi"}
          className="absolute -right-3 top-20 z-10 flex size-6 items-center justify-center rounded-full border border-outline-variant bg-surface-container-lowest text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container hover:text-primary"
          onClick={onToggleCollapsed}
          title={collapsed ? "Lebarkan navigasi" : "Susutkan navigasi"}
          type="button"
        >
          <IconChevronRight
            className={collapsed ? "size-3.5" : "size-3.5 rotate-180"}
          />
        </button>
      </aside>

      <aside
        aria-hidden={!mobileOpen}
        aria-label="Navigasi utama"
        aria-modal={mobileOpen ? "true" : undefined}
        className={[
          RAIL_BASE,
          "fixed flex w-[280px] transition-transform duration-200 ease-[cubic-bezier(0.2,0,0,1)] motion-reduce:transition-none lg:hidden",
          mobileOpen ? "translate-x-0" : "-translate-x-full",
        ].join(" ")}
        id="app-sidebar-mobile"
        inert={!mobileOpen}
        ref={mobileDialogRef}
        role="dialog"
      >
        <div className="flex h-16 shrink-0 items-center justify-between border-b border-outline-variant px-4">
          <Brand />
          <button
            aria-label="Tutup navigasi"
            className="flex size-8 items-center justify-center rounded-md border border-outline-variant text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low hover:text-on-surface"
            onClick={onCloseMobile}
            ref={closeRef}
            type="button"
          >
            <IconClose className="size-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-3 py-4">
          <MainNav collapsed={false} onNavigate={onCloseMobile} />
        </div>

        <div className="shrink-0 border-t border-outline-variant p-3">
          <UserChip demo={demo} />
        </div>
      </aside>
    </>
  );
}
