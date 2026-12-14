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
    <div className="flex items-center gap-[9px]">
      <span className="flex items-center gap-[8.5px] rounded-md border border-outline-variant bg-surface-container-low px-2 py-1.5">
        <span className="text-[11.5px] font-bold leading-5 tracking-[0.2px] text-on-surface-variant">Pengusul</span>
        {name ? (
          <>
            <span aria-hidden="true" className="h-4 w-px bg-outline-variant" />
            <span className="text-[11.5px] font-bold leading-5">{name}</span>
          </>
        ) : null}
      </span>
      <button
        className="flex items-center gap-1 rounded-md border border-outline-variant px-[7px] py-1.5 text-[12px] font-bold leading-5 transition-colors duration-100 ease-out hover:bg-surface-container-low"
        onClick={handleLogout}
        type="button"
      >
        <IconLogout className="size-3.5" />
        Keluar
      </button>
    </div>
  );
}
