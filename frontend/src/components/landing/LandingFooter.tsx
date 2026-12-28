import Link from "next/link";

import { PrivacyDialog } from "@/components/layout/PrivacyDialog";
import { LANDING_NAV } from "@/lib/landing/content";

const FOOTER_LINK_CLASS =
  "text-[13px] leading-[1.6] underline-offset-4 hover:text-landing-accent hover:underline";

const PRIVACY_TRIGGER_CLASS =
  "inline-flex min-h-6 items-center text-[13px] font-bold leading-[1.6] text-landing-ink underline decoration-1 underline-offset-4 transition-colors duration-100 ease-out hover:text-landing-accent";

export function LandingFooter() {
  return (
    <footer className="border-t border-landing-ink bg-landing-paper">
      <div className="mx-auto grid max-w-[1440px] grid-cols-12 border-x border-landing-ink/15">
        <div className="col-span-12 border-b border-landing-ink/20 px-5 py-8 md:col-span-6 md:border-b-0 md:border-r md:px-8 lg:px-12">
          <p className="flex items-center gap-2.5 text-[20px] font-bold uppercase leading-none tracking-[-0.045em]">
            Telisik
            <span aria-hidden="true" className="size-2 bg-landing-accent" />
          </p>
          <p className="mt-3 max-w-[420px] text-[13px] leading-[1.6] text-landing-ink/70">
            Alat bantu pemeriksaan awal proposal. Hasilnya bukan keputusan
            resmi pemberi dana atau lembaga.
          </p>
        </div>
        <div className="col-span-6 border-r border-landing-ink/20 px-5 py-8 md:col-span-3 md:px-8">
          <p className="text-[11px] font-bold uppercase leading-none tracking-[0.08em]">
            Halaman
          </p>
          <ul className="mt-4 space-y-1.5">
            {LANDING_NAV.map((item) => (
              <li key={item.href}>
                <Link className={FOOTER_LINK_CLASS} href={item.href}>
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
        </div>
        <div className="col-span-6 px-5 py-8 md:col-span-3 md:px-8">
          <p className="text-[11px] font-bold uppercase leading-none tracking-[0.08em]">
            Akun
          </p>
          <ul className="mt-4 space-y-1.5">
            <li>
              <Link className={FOOTER_LINK_CLASS} href="/login?next=%2Fberanda">
                Masuk
              </Link>
            </li>
            <li>
              <Link className={FOOTER_LINK_CLASS} href="/daftar">
                Buat akun
              </Link>
            </li>
            <li>
              <PrivacyDialog
                className={PRIVACY_TRIGGER_CLASS}
                label="Kebijakan privasi"
              />
            </li>
          </ul>
        </div>
      </div>
    </footer>
  );
}
