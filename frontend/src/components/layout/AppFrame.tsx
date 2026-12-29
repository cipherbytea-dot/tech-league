"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { AuthLayout } from "@/components/auth/AuthLayout";
import { AppShell } from "@/components/layout/AppShell";
import {
  isAuthRoute,
  isPublicLanding,
  requiresAuth,
  unauthRedirect,
} from "@/lib/auth/guards";
import { clearAccessToken, isTokenValid } from "@/lib/auth/token";

const SESSION_CHECK_INTERVAL_MS = 15_000;

interface AppFrameProps {
  children: React.ReactNode;
}

export function AppFrame({ children }: AppFrameProps) {
  const pathname = usePathname();
  const router = useRouter();
  const isLanding = isPublicLanding(pathname);
  const needsAuth = requiresAuth(pathname);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (isLanding) {
      return;
    }
    const target = unauthRedirect(pathname, window.location.search, {
      hasToken: isTokenValid(),
    });
    if (target) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setReady(false);
      router.replace(target);
      return;
    }
    setReady(!needsAuth || isTokenValid());
    if (!needsAuth) {
      return;
    }
    const timer = window.setInterval(() => {
      if (isTokenValid()) {
        return;
      }
      clearAccessToken();
      const expiredTarget = unauthRedirect(pathname, window.location.search, {
        hasToken: false,
      });
      if (expiredTarget) {
        router.replace(expiredTarget);
      }
    }, SESSION_CHECK_INTERVAL_MS);
    return () => window.clearInterval(timer);
  }, [isLanding, needsAuth, pathname, router]);

  if (isLanding) {
    return <>{children}</>;
  }

  if (isAuthRoute(pathname)) {
    return <AuthLayout>{children}</AuthLayout>;
  }

  if (needsAuth && !ready) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface">
        <p className="text-body-md text-on-surface-variant">Memeriksa sesi…</p>
      </div>
    );
  }

  return <AppShell>{children}</AppShell>;
}
