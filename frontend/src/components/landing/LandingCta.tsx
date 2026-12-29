"use client";

import Link from "next/link";

import { useHasValidSession } from "@/lib/auth/useHasValidSession";
import { landingPrimaryCta } from "@/lib/landing/session";

interface LandingCtaProps {
  className: string;
}

export function LandingCta({ className }: LandingCtaProps) {
  const hasSession = useHasValidSession();
  const cta = landingPrimaryCta(hasSession);
  return (
    <Link className={className} href={cta.href}>
      {cta.label}
    </Link>
  );
}
