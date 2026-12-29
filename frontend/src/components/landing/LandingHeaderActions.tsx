import Link from "next/link";

import { LANDING_MOBILE_DRAWER_ID } from "@/components/landing/LandingMobileDrawer";
import { landingPrimaryCta } from "@/lib/landing/session";

const PRIMARY_CTA_CLASS =
  "inline-flex items-center justify-center whitespace-nowrap rounded-md bg-landing-cobalt px-3.5 py-[9px] text-sm font-semibold text-white transition-colors duration-200 hover:bg-landing-cobalt-hover active:translate-y-px md:px-5 md:py-[11px]";

interface LandingHeaderActionsProps {
  hasSession: boolean;
  menuOpen: boolean;
  onToggleMenu: () => void;
}

export function LandingHeaderActions({
  hasSession,
  menuOpen,
  onToggleMenu,
}: LandingHeaderActionsProps) {
  const primaryCta = landingPrimaryCta(hasSession);
  return (
    <div className="flex items-center gap-2.5 md:gap-5">
      {hasSession ? null : (
        <Link
          className="hidden whitespace-nowrap text-sm font-medium text-landing-muted transition-colors hover:text-landing-ink md:inline"
          href="/login?next=%2Fberanda"
        >
          Masuk
        </Link>
      )}
      <Link className={PRIMARY_CTA_CLASS} href={primaryCta.href}>
        {primaryCta.label}
      </Link>
      <button
        aria-controls={LANDING_MOBILE_DRAWER_ID}
        aria-expanded={menuOpen}
        aria-label={menuOpen ? "Tutup menu navigasi" : "Buka menu navigasi"}
        className="inline-flex size-[38px] items-center justify-center rounded-md border border-landing-line text-landing-ink transition-colors hover:bg-landing-surface md:hidden"
        onClick={onToggleMenu}
        type="button"
      >
        <svg
          aria-hidden="true"
          fill="none"
          height="20"
          stroke="currentColor"
          strokeLinecap="round"
          strokeWidth="2"
          viewBox="0 0 24 24"
          width="20"
        >
          <line x1="4" x2="20" y1="7" y2="7" />
          <line x1="4" x2="20" y1="12" y2="12" />
          <line x1="4" x2="20" y1="17" y2="17" />
        </svg>
      </button>
    </div>
  );
}
