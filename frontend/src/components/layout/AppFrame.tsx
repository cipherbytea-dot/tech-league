"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { AuthLayout } from "@/components/auth/AuthLayout";
import { AppShell } from "@/components/layout/AppShell";
import {
  isAuthRoute,
  isDemoMode,
  isProtectedRoute,
  unauthRedirect,
} from "@/lib/auth/guards";
import { readAccessToken } from "@/lib/auth/token";

interface AppFrameProps {
  children: React.ReactNode;
}

export function AppFrame({ children }: AppFrameProps) {
  const pathname = usePathname();
  const router = useRouter();
  const demo = isDemoMode();
  const protectedRoute = isProtectedRoute(pathname);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const target = unauthRedirect(pathname, window.location.search, {
      demo,
      hasToken: Boolean(readAccessToken()),
    });
    if (target) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setReady(false);
      router.replace(target);
      return;
    }
    setReady(demo || !protectedRoute || Boolean(readAccessToken()));
  }, [demo, pathname, protectedRoute, router]);

  if (isAuthRoute(pathname)) {
    return <AuthLayout>{children}</AuthLayout>;
  }

  if (protectedRoute && !demo && !ready) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface">
        <p className="text-body-md text-on-surface-variant">Memeriksa sesi…</p>
      </div>
    );
  }

  return <AppShell>{children}</AppShell>;
}
