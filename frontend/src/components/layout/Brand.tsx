import Link from "next/link";

import { TelisikLogo } from "@/components/brand/TelisikLogo";

interface BrandProps {
  compact?: boolean;
  href?: string;
  showMobileTagline?: boolean;
}

export function Brand({
  compact = false,
  href = "/",
  showMobileTagline = false,
}: BrandProps) {
  return (
    <Link
      aria-label="Telisik Cek Proposal, kembali ke beranda"
      className="flex shrink-0 items-center gap-2"
      href={href}
    >
      <TelisikLogo className="size-8 shrink-0" />
      {compact ? null : (
        <span className="relative -top-px flex items-baseline gap-2">
          <span className="font-serif text-[18px] font-bold leading-none tracking-[-0.4px]">
            Telisik
          </span>
          <span
            className={`${
              showMobileTagline ? "inline" : "hidden sm:inline"
            } font-mono text-[10.85px] font-medium leading-none tracking-[-0.3px] text-on-surface-variant`}
          >
            Cek Proposal
          </span>
        </span>
      )}
    </Link>
  );
}
