"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

interface NavItem {
  href: string;
  label: string;
  isActive: (pathname: string) => boolean;
}

function buildNavItems(projectId: string): NavItem[] {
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
  const projectMatch = pathname.match(/^\/projects\/([^/]+)/);
  const projectId = projectMatch?.[1] ?? "demo";
  const items = buildNavItems(projectId);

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
              "rounded-md text-body-md transition-colors duration-100 ease-out",
              variant === "desktop" ? "px-3 py-2" : "px-3 py-2.5",
              active
                ? "bg-secondary-container font-bold text-on-secondary-container"
                : "text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface",
            ].join(" ")}
            href={item.href}
            key={item.href}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
