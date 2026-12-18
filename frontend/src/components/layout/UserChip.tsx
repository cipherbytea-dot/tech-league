"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { LogoutConfirmDialog } from "@/components/auth/LogoutConfirmDialog";
import { IconLogout } from "@/components/icons";
import { getCurrentUser } from "@/lib/api/auth";
import type { AuthUser } from "@/lib/api/types";
import { clearAccessToken } from "@/lib/auth/token";
import { initialsOf } from "@/lib/layout/sidebar";

interface UserChipProps {
  demo: boolean;
  compact?: boolean;
}

const DEMO_NAME = "Dr. Rina Kusuma";

export function UserChip({ demo, compact = false }: UserChipProps) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [user, setUser] = useState<AuthUser | null>(null);
  const name = demo ? DEMO_NAME : (user?.full_name ?? "akun Anda");
  const roleLabel = demo ? "Pengusul" : user?.role === "peninjau" ? "Peninjau" : "Pengusul";

  useEffect(() => {
    if (demo) {
      return;
    }
    let cancelled = false;
    getCurrentUser()
      .then((profile) => {
        if (!cancelled) {
          setUser(profile);
        }
      })
      .catch(() => {
        // Profil opsional untuk tampilan; galat sesi ditangani penjaga rute.
      });
    return () => {
      cancelled = true;
    };
  }, [demo]);

  function confirmLogout() {
    clearAccessToken();
    setOpen(false);
    router.push("/login");
    router.refresh();
  }

  if (compact) {
    return (
      <>
        <div className="flex flex-col items-center gap-2">
          <span
            className="flex size-9 items-center justify-center rounded-full border border-outline-variant bg-surface-container-low font-mono text-[11px] font-semibold text-primary"
            title={`${roleLabel} · ${name}`}
          >
            {initialsOf(demo ? DEMO_NAME : (user?.full_name ?? null))}
          </span>
          <button
            aria-label="Keluar"
            className="flex size-9 items-center justify-center rounded-md border border-outline-variant text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low hover:text-on-surface"
            onClick={() => setOpen(true)}
            title="Keluar"
            type="button"
          >
            <IconLogout className="size-4" />
          </button>
        </div>
        <LogoutConfirmDialog
          name={name}
          onClose={() => setOpen(false)}
          onConfirm={confirmLogout}
          open={open}
        />
      </>
    );
  }

  return (
    <>
      <div className="flex flex-col gap-2">
        <div className="flex items-center gap-2 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2">
          <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-surface-container font-mono text-[11px] font-semibold text-primary">
            {initialsOf(demo ? DEMO_NAME : (user?.full_name ?? null))}
          </span>
          <span className="min-w-0">
            <span className="block text-[11.5px] font-bold leading-5 tracking-[0.2px] text-on-surface-variant">
              {roleLabel}
            </span>
            <span className="block truncate text-[12.5px] font-bold leading-5 text-on-surface">
              {name}
            </span>
          </span>
        </div>
        <button
          className="flex h-9 w-full items-center justify-center gap-1.5 rounded-md border border-outline-variant text-[12px] font-bold leading-5 text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low hover:text-on-surface"
          onClick={() => setOpen(true)}
          type="button"
        >
          <IconLogout className="size-3.5" />
          Keluar
        </button>
      </div>
      <LogoutConfirmDialog
        name={name}
        onClose={() => setOpen(false)}
        onConfirm={confirmLogout}
        open={open}
      />
    </>
  );
}
