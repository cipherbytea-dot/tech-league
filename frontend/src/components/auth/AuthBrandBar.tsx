import { Brand } from "@/components/layout/Brand";

export const AUTH_NOTE = "Simpan otomatis 7 hari · Tidak melatih AI";

interface AuthBrandBarProps {
  showNote?: boolean;
}

export function AuthBrandBar({ showNote = true }: AuthBrandBarProps) {
  return (
    <div className="mb-7 flex w-full items-center justify-center lg:justify-between">
      <Brand showMobileTagline size="large" />
      {showNote ? (
        <p className="hidden font-mono text-[11px] font-medium leading-[16px] text-on-surface-variant lg:block">
          {AUTH_NOTE}
        </p>
      ) : null}
    </div>
  );
}
