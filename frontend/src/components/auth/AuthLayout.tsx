import type { ReactNode } from "react";

interface AuthLayoutProps {
  children: ReactNode;
}

export function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <main className="flex min-h-screen w-full flex-col items-center justify-center bg-surface px-4 py-10 sm:px-6">
      {children}
    </main>
  );
}
