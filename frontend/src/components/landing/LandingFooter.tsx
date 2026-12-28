import Link from "next/link";

import { PrivacyDialog } from "@/components/layout/PrivacyDialog";
import { LandingLogo } from "@/components/landing/LandingLogo";
import { LANDING_NAV } from "@/lib/landing/content";

const LINK_CLASS =
  "inline-flex min-h-6 items-center text-sm text-landing-muted transition-colors hover:text-landing-ink";

export function LandingFooter() {
  return (
    <footer className="border-t border-landing-line pb-16 pt-14">
      <div className="mx-auto max-w-[1200px] px-5 md:px-7 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-2 md:gap-9 lg:grid-cols-[1.8fr_1fr_1fr] lg:gap-12">
          <div className="md:col-span-2 lg:col-span-1">
            <Link
              aria-label="TELISIK Beranda"
              className="inline-flex items-center gap-2.5 font-landing-display text-lg font-extrabold leading-none tracking-[-0.03em] text-landing-ink"
              href="/"
            >
              <LandingLogo className="size-6" />
              <span>TELISIK</span>
            </Link>
            <p className="mt-3.5 max-w-[340px] text-sm leading-[1.6] text-landing-muted">
              Alat bantu pemeriksaan awal proposal. Hasilnya bukan keputusan
              resmi pemberi dana atau lembaga.
            </p>
          </div>

          <div>
            <h4 className="mb-4 font-landing-display text-sm font-bold text-landing-ink">
              Halaman
            </h4>
            <ul className="flex flex-col gap-2.5">
              {LANDING_NAV.map((item) => (
                <li key={item.href}>
                  <a className={LINK_CLASS} href={item.href}>
                    {item.label}
                  </a>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h4 className="mb-4 font-landing-display text-sm font-bold text-landing-ink">
              Akun
            </h4>
            <ul className="flex flex-col gap-2.5">
              <li>
                <Link className={LINK_CLASS} href="/login?next=%2Fberanda">
                  Masuk
                </Link>
              </li>
              <li>
                <Link className={LINK_CLASS} href="/daftar">
                  Buat akun
                </Link>
              </li>
              <li>
                <PrivacyDialog
                  className={LINK_CLASS}
                  label="Kebijakan privasi"
                />
              </li>
            </ul>
          </div>
        </div>
      </div>
    </footer>
  );
}
