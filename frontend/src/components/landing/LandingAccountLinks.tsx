"use client";

import Link from "next/link";

import { PrivacyDialog } from "@/components/layout/PrivacyDialog";
import { useHasValidSession } from "@/lib/auth/useHasValidSession";
import { landingAccountLinks } from "@/lib/landing/session";

interface LandingAccountLinksProps {
  linkClassName: string;
}

export function LandingAccountLinks({
  linkClassName,
}: LandingAccountLinksProps) {
  const hasSession = useHasValidSession();
  return (
    <>
      {landingAccountLinks(hasSession).map((link) => (
        <li key={link.href}>
          <Link className={linkClassName} href={link.href}>
            {link.label}
          </Link>
        </li>
      ))}
      <li>
        <PrivacyDialog className={linkClassName} label="Kebijakan privasi" />
      </li>
    </>
  );
}
