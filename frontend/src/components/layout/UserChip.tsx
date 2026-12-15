"use client";

import { useRouter } from "next/navigation";

import { IconLogout } from "@/components/icons";
import { initialsOf } from "@/lib/layout/sidebar";

interface UserChipProps {
  demo: boolean;
  compact?: boolean;
}

export function UserChip({ demo, compact = false }: UserChipProps) {
  const router = useRouter();
  const name = demo ? "Dr. Rina Kusuma" : null;

  function handleLogout() {
    window.localStorage.removeItem("telisik.access_token");
    router.push("/");
    router.refresh();
  }

  if (compact) {
    const identity = name ? `Pengusul · ${name}` : "Pengusul";
    return (
      <div className="flex flex-col items-center gap-2">
        <span
          className="flex size-9 items-center justify-center rounded-full border border-outline-variant bg-surface-container-low font-mono text-[11px] font-semibold text-primary"
          title={identity}
        >
          {initialsOf(name)}
        </span>
        <button
          aria-label="Keluar"
          className="flex size-9 items-center justify-center rounded-md border border-outline-variant text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low hover:text-on-surface"
          onClick={handleLogout}
          title="Keluar"
          type="button"
        >
          <IconLogout className="size-4" />
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2">
        <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-surface-container font-mono text-[11px] font-semibold text-primary">
          {initialsOf(name)}
        </span>
        <span className="min-w-0">
          <span className="block text-[11.5px] font-bold leading-5 tracking-[0.2px] text-on-surface-variant">
            Pengusul
          </span>
          <span className="block truncate text-[12.5px] font-bold leading-5 text-on-surface">
            {name ?? "Akun Anda"}
          </span>
        </span>
      </div>
      <button
        className="flex h-9 w-full items-center justify-center gap-1.5 rounded-md border border-outline-variant text-[12px] font-bold leading-5 text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low hover:text-on-surface"
        onClick={handleLogout}
        type="button"
      >
        <IconLogout className="size-3.5" />
        Keluar
      </button>
    </div>
  );
}
