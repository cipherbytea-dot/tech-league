import Link from "next/link";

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
      <span className="flex size-8 items-center justify-center rounded-md bg-primary text-on-primary">
        <svg
          aria-hidden="true"
          fill="none"
          height="18"
          viewBox="0 0 24 24"
          width="18"
        >
          <path
            d="M6 3.5h8l4 4v13H6z"
            stroke="currentColor"
            strokeLinejoin="round"
            strokeWidth="1.6"
          />
          <path
            d="M14 3.5v4.5h4M9 13h6M9 16.5h4"
            stroke="currentColor"
            strokeLinecap="round"
            strokeWidth="1.6"
          />
          <path
            d="m8.5 9.5 1.5 1.5 2.5-2.5"
            stroke="currentColor"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth="1.6"
          />
        </svg>
      </span>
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
