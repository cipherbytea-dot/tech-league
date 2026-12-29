import Link from "next/link";

import { LANDING_NAV } from "@/lib/landing/content";
import { landingDrawerAccountLink } from "@/lib/landing/session";

export const LANDING_MOBILE_DRAWER_ID = "landing-mobile-drawer";

const DRAWER_LINK_CLASS =
  "border-b border-landing-line py-3.5 text-base font-medium text-landing-ink last:border-b-0";

interface LandingMobileDrawerProps {
  hasSession: boolean;
  onClose: () => void;
}

export function LandingMobileDrawer({
  hasSession,
  onClose,
}: LandingMobileDrawerProps) {
  const accountLink = landingDrawerAccountLink(hasSession);
  return (
    <div
      className="absolute inset-x-0 top-full border-b border-landing-line bg-white px-5 pb-6 pt-4 shadow-[0_12px_28px_rgba(13,17,23,0.08)] md:hidden"
      id={LANDING_MOBILE_DRAWER_ID}
    >
      <nav aria-label="Navigasi seluler" className="flex flex-col">
        {LANDING_NAV.map((item) => (
          <a
            className={DRAWER_LINK_CLASS}
            href={item.href}
            key={item.href}
            onClick={onClose}
          >
            {item.label}
          </a>
        ))}
        <Link
          className={DRAWER_LINK_CLASS}
          href={accountLink.href}
          onClick={onClose}
        >
          {accountLink.label}
        </Link>
      </nav>
    </div>
  );
}
