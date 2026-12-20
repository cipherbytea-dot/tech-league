"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ComponentType, SVGProps } from "react";

import {
  IconClock,
  IconHome,
  IconPlusDocument,
  IconSearch,
  IconShield,
} from "@/components/icons";
import { useDemoEmpty } from "@/lib/home/useDemoEmpty";
import { DEMO_PROJECT_ID } from "@/lib/tracking/demo";
import { isTokenValid } from "@/lib/auth/token";

interface NavItem {
  href: string;
  label: string;
  icon: ComponentType<SVGProps<SVGSVGElement>>;
  isActive: (pathname: string) => boolean;
  badge?: number;
}

function buildNavItems(projectId: string, approvals: number): NavItem[] {
  const items: NavItem[] = [
    {
      href: "/",
      icon: IconHome,
      isActive: (pathname) => pathname === "/",
      label: "Beranda",
    },
    {
      href: "/projects/new",
      icon: IconPlusDocument,
      isActive: (pathname) => pathname === "/projects/new",
      label: "Buat Proyek",
    },
  ];

  if (projectId) {
    items.push(
      {
        href: `/projects/${projectId}/ruang-kerja`,
        icon: IconSearch,
        isActive: (pathname) => pathname.includes("/ruang-kerja"),
        label: "Ruang Kerja",
      },
      {
        badge: approvals,
        href: `/projects/${projectId}/persetujuan`,
        icon: IconShield,
        isActive: (pathname) => pathname.includes("/persetujuan"),
        label: "Persetujuan",
      },
      {
        href: `/projects/${projectId}/riwayat`,
        icon: IconClock,
        isActive: (pathname) => pathname.includes("/riwayat"),
        label: "Riwayat",
      },
    );
  }

  return items;
}

interface MainNavProps {
  collapsed: boolean;
  onNavigate?: () => void;
}

export function MainNav({ collapsed, onNavigate }: MainNavProps) {
  const pathname = usePathname();
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1" && !isTokenValid();
  const emptyDemo = useDemoEmpty();
  const approvals = demo ? (emptyDemo ? 0 : 2) : 0;

  const projectMatch = pathname.match(/^\/projects\/([^/]+)/);
  const routeId = projectMatch?.[1];
  // Jika tidak ada sesi valid, pakai proyek demo sebagai placeholder. Bila
  // sudah login tapi belum membuka proyek, jangan paksa ID proyek demo.
  const projectId =
    routeId && routeId !== "new"
      ? routeId
      : demo
      ? DEMO_PROJECT_ID
      : "";
  const items = buildNavItems(projectId, approvals);

  return (
    <nav aria-label="Navigasi utama">
      <ul className="space-y-1">
        {items.map((item) => {
          const active = item.isActive(pathname);
          const showBadge = item.badge !== undefined && item.badge > 0;
          return (
            <li key={item.href}>
              <Link
                aria-current={active ? "page" : undefined}
                aria-label={
                  showBadge
                    ? `${item.label}, ${item.badge} menunggu`
                    : item.label
                }
                className={[
                  "group relative flex h-11 items-center gap-3 rounded-md text-[13.5px] leading-5 tracking-[0.35px] transition-colors duration-100 ease-out",
                  collapsed ? "justify-center px-0" : "px-3",
                  active
                    ? "bg-surface-container font-bold text-primary"
                    : "text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface",
                ].join(" ")}
                href={item.href}
                onClick={onNavigate}
                title={collapsed ? item.label : undefined}
              >
                {active ? (
                  <span
                    aria-hidden="true"
                    className="absolute inset-y-2 left-0 w-0.5 rounded-full bg-primary"
                  />
                ) : null}
                <item.icon className="size-5 shrink-0" />
                <span className={collapsed ? "sr-only" : "truncate"}>
                  {item.label}
                </span>
                {showBadge ? (
                  collapsed ? (
                    <span
                      aria-hidden="true"
                      className="absolute right-2 top-2 size-2 rounded-full bg-primary-container ring-2 ring-surface-container-lowest"
                    />
                  ) : (
                    <span className="ml-auto flex min-w-[17px] items-center justify-center rounded-sm bg-secondary-container px-1 py-px font-mono text-[10px] font-medium leading-[15px] text-on-secondary-container">
                      {item.badge}
                    </span>
                  )
                ) : null}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
