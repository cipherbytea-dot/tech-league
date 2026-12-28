import Link from "next/link";

import { LANDING_NAV } from "@/lib/landing/content";

export function LandingHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-landing-ink bg-landing-paper">
      <div className="mx-auto grid h-16 max-w-[1440px] grid-cols-12 border-x border-landing-ink/15">
        <Link
          className="col-span-5 flex items-center gap-2.5 border-r border-landing-ink/15 px-4 md:col-span-3 md:px-8"
          href="/"
        >
          <span className="text-[20px] font-bold uppercase leading-none tracking-[-0.045em]">
            Telisik
          </span>
          <span aria-hidden="true" className="size-2 bg-landing-accent" />
          <span className="hidden text-[12px] font-medium leading-none text-landing-ink/65 lg:inline">
            Cek Proposal
          </span>
        </Link>
        <nav
          aria-label="Bagian halaman"
          className="col-span-6 hidden items-center gap-7 border-r border-landing-ink/15 px-8 md:flex"
        >
          {LANDING_NAV.map((item) => (
            <Link
              className="text-[13px] font-bold leading-none underline-offset-4 hover:text-landing-accent hover:underline"
              href={item.href}
              key={item.href}
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="col-span-7 flex items-center justify-end gap-4 px-4 md:col-span-3 md:px-4 lg:gap-6 lg:px-8">
          <Link
            className="whitespace-nowrap text-[13px] font-bold leading-none underline decoration-1 underline-offset-4 hover:text-landing-accent"
            href="/login?next=%2Fberanda"
          >
            Masuk
          </Link>
          <Link
            className="inline-flex h-10 items-center justify-center whitespace-nowrap bg-landing-accent px-3 text-[13px] font-bold leading-none text-white transition-colors duration-100 ease-out hover:bg-landing-ink lg:px-4"
            href="/daftar"
          >
            Buat akun
          </Link>
        </div>
      </div>
    </header>
  );
}
