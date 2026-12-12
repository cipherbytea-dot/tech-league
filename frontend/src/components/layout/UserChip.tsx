"use client";

import { useRouter } from "next/navigation";

import { IconLogout } from "@/components/icons";

interface UserChipProps {
  demo: boolean;
}

export function UserChip({ demo }: UserChipProps) {
  const router = useRouter();
  const name = demo ? "Dr. Rina Kusuma" : null;

  function handleLogout() {
    window.localStorage.removeItem("telisik.access_token");
    router.push("/");
    router.refresh();
  }

  return (
    <div className="flex items-center gap-2">
      <span className="flex items-center gap-2 rounded-full border border-outline-variant px-3 py-1.5">
        <span className="text-label-sm uppercase tracking-[0.08em] text-on-surface-variant">
          Pengusul
        </span>
        {name ? (
          <>
            <span aria-hidden="true" className="h-4 w-px bg-outline-variant" />
            <span className="text-label-lg">{name}</span>
          </>
        ) : null}
      </span>
      <button
        className="flex items-center gap-1.5 rounded-full border border-outline-variant px-3 py-1.5 text-label-lg transition-colors duration-100 ease-out hover:bg-surface-container-low"
        onClick={handleLogout}
        type="button"
      >
        <IconLogout className="size-4" />
        Keluar
      </button>
    </div>
  );
}
