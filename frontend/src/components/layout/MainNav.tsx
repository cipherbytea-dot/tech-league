"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { useDemoEmpty } from "@/lib/home/useDemoEmpty";

interface NavItem {
  href: string;
  label: string;
  isActive: (pathname: string) => boolean;
  badge?: number;
}

function buildNavItems(projectId: string, approvals: number): NavItem[] {
  return [
    {
      href: "/",
      label: "Beranda",
      isActive: (pathname) => pathname === "/",
    },
    {
      href: "/projects/new",
      label: "Buat Proyek",
      isActive: (pathname) => pathname === "/projects/new",
    },
    {
      href: `/projects/${projectId}/ruang-kerja`,
      label: "Ruang Kerja",
      isActive: (pathname) => pathname.includes("/ruang-kerja"),
    },
    {
      href: `/projects/${projectId}/persetujuan`,
      label: "Persetujuan",
      isActive: (pathname) => pathname.includes("/persetujuan"),
      badge: approvals,
    },
    {
      href: `/projects/${projectId}/riwayat`,
      label: "Riwayat",
      isActive: (pathname) => pathname.includes("/riwayat"),
    },
  ];
}

interface MainNavProps {
  variant?: "desktop" | "mobile";
}

export function MainNav({ variant = "desktop" }: MainNavProps) {
  const pathname = usePathname();
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";
  const emptyDemo = useDemoEmpty();
  const approvals = demo ? (emptyDemo ? 0 : 2) : 0;

  const projectMatch = pathname.match(/^\/projects\/([^/]+)/);
  const projectId = projectMatch?.[1] ?? "demo";
  const items = buildNavItems(projectId, approvals);

  return (
    <nav
      aria-label="Navigasi utama"
      className={
        variant === "desktop"
          ? "flex items-center gap-1"
          : "flex flex-col gap-1 px-page-margin py-gutter-md"
      }
    >
      {items.map((item) => {
        const active = item.isActive(pathname);
        return (
          <Link
            aria-current={active ? "page" : undefined}
            className={[
              "flex items-center gap-1.5 rounded-md transition-colors duration-100 ease-out",
              variant === "desktop" ? "px-4 py-0.5" : "px-3 py-2.5",
              active
                ? "bg-surface-container text-[11.25px] font-bold leading-5 text-primary"
                : "text-[13.5px] leading-5 tracking-[0.35px] text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface",
            ].join(" ")}
            href={item.href}
            key={item.href}
          >
            {item.label}
            {item.badge !== undefined ? (
              <span className="flex min-w-[17px] items-center justify-center rounded-sm bg-secondary-container px-1 py-px font-mono text-[10px] font-medium leading-[15px] text-on-secondary-container">
                {item.badge}
              </span>
            ) : null}
          </Link>
        );
      })}
    </nav>
  );
}
