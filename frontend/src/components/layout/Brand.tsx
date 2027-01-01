import Link from "next/link";

import { TelisikLogo } from "@/components/brand/TelisikLogo";

interface BrandProps {
  compact?: boolean;
  href?: string;
  showMobileTagline?: boolean;
  size?: "default" | "large";
}

export function Brand({
  compact = false,
  href = "/",
  showMobileTagline = false,
  size = "default",
}: BrandProps) {
  const large = size === "large";
  return (
    <Link
      aria-label="Telisik Cek Proposal, kembali ke beranda"
      className={`flex shrink-0 items-center ${large ? "gap-2.5" : "gap-2"}`}
      href={href}
    >
      <TelisikLogo className={large ? "size-11 shrink-0" : "size-8 shrink-0"} />
      {compact ? null : (
        <span
          className={`relative -top-px flex items-baseline ${
            large ? "gap-2.5" : "gap-2"
          }`}
        >
          <span
            className={`font-serif font-bold leading-none tracking-[-0.4px] ${
              large ? "text-[24px]" : "text-[18px]"
            }`}
          >
            Telisik
          </span>
          <span
            className={`${
              showMobileTagline ? "inline" : "hidden sm:inline"
            } font-mono font-medium leading-none tracking-[-0.3px] text-on-surface-variant ${
              large ? "text-xs" : "text-[10.85px]"
            }`}
          >
            Cek Proposal
          </span>
        </span>
      )}
    </Link>
  );
}
