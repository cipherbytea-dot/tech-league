"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ComponentType, type SVGProps } from "react";

import {
  IconClock,
  IconHome,
  IconPlusDocument,
  IconSearch,
  IconShield,
} from "@/components/icons";
import { listProjects } from "@/lib/api/projects";
import { APP_HOME_PATH, resolveDemoMode } from "@/lib/auth/guards";
import { isTokenValid } from "@/lib/auth/token";
import { useDemoEmpty } from "@/lib/home/useDemoEmpty";
import { projectNavHref, sidebarProjectId } from "@/lib/layout/nav";
import {
  awaitingApprovalCount,
  latestProject,
} from "@/lib/projects/select";
import { DEMO_PROJECT_ID } from "@/lib/tracking/demo";

interface NavItem {
  href: string;
  label: string;
  icon: ComponentType<SVGProps<SVGSVGElement>>;
  isActive: (pathname: string) => boolean;
  badge?: number;
}

function buildNavItems(projectId: string | null, approvals: number): NavItem[] {
  return [
    {
      href: APP_HOME_PATH,
      icon: IconHome,
      isActive: (pathname) => pathname === APP_HOME_PATH,
      label: "Beranda",
    },
    {
      href: "/projects/new",
      icon: IconPlusDocument,
      isActive: (pathname) => pathname === "/projects/new",
      label: "Buat Proyek",
    },
    {
      href: projectNavHref(projectId, "ruang-kerja"),
      icon: IconSearch,
      isActive: (pathname) => pathname.includes("/ruang-kerja"),
      label: "Ruang Kerja",
    },
    {
      badge: approvals,
      href: projectNavHref(projectId, "persetujuan"),
      icon: IconShield,
      isActive: (pathname) => pathname.includes("/persetujuan"),
      label: "Persetujuan",
    },
    {
      href: projectNavHref(projectId, "riwayat"),
      icon: IconClock,
      isActive: (pathname) => pathname.includes("/riwayat"),
      label: "Riwayat",
    },
  ];
}

interface MainNavProps {
  collapsed: boolean;
  onNavigate?: () => void;
}

export function MainNav({ collapsed, onNavigate }: MainNavProps) {
  const pathname = usePathname();
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";
  const effectiveDemo = resolveDemoMode(demo, isTokenValid());
  const emptyDemo = useDemoEmpty();
  const projectMatch = pathname.match(/^\/projects\/([^/]+)/);
  const routeId = projectMatch?.[1] ?? null;
  const [latestProjectId, setLatestProjectId] = useState<string | null>(null);
  const [pendingCount, setPendingCount] = useState(0);

  useEffect(() => {
    if (effectiveDemo) {
      return;
    }
    let cancelled = false;
    async function load() {
      try {
        const response = await listProjects({ limit: 100 });
        if (!cancelled) {
          setLatestProjectId(latestProject(response.items)?.id ?? null);
          setPendingCount(awaitingApprovalCount(response.items));
        }
      } catch {
        // Tanpa daftar proyek, tautan jatuh ke empty state Ruang Kerja.
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [effectiveDemo, pathname]);
  const approvals = effectiveDemo ? (emptyDemo ? 0 : 2) : pendingCount;

  // Proyek demo hanya untuk pengunjung tanpa sesi; pengguna yang masuk selalu
  // diarahkan ke proyeknya sendiri atau empty state Ruang Kerja.
  const projectId = effectiveDemo
    ? DEMO_PROJECT_ID
    : sidebarProjectId(routeId, latestProjectId);
  const items = buildNavItems(projectId, approvals);

  return (
    <nav aria-label="Navigasi utama">
      <ul className="space-y-1">
        {items.map((item) => {
          const active = item.isActive(pathname);
          const showBadge = item.badge !== undefined && item.badge > 0;
          return (
            <li key={item.label}>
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
                    className="animate-slide-in-8 absolute inset-y-2 left-0 w-0.5 rounded-full bg-primary"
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
                      className="animate-badge-pop absolute right-2 top-2 size-2 rounded-full bg-primary-container ring-2 ring-surface-container-lowest"
                      key={item.badge}
                    />
                  ) : (
                    <span
                      className="animate-badge-pop ml-auto flex min-w-[17px] items-center justify-center rounded-sm bg-secondary-container px-1 py-px font-mono text-[10px] font-medium leading-[15px] text-on-secondary-container"
                      key={item.badge}
                    >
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
