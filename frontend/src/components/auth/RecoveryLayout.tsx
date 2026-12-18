import type { ReactNode } from "react";

import { Brand } from "@/components/layout/Brand";
import {
  IconClock,
  IconDocument,
  IconShield,
} from "@/components/icons";

const RECOVERY_POINTS = [
  {
    icon: IconClock,
    title: "Tautan Berlaku 30 Menit",
    body: "Tautan pemulihan hanya dapat digunakan satu kali untuk menjaga keamanan akun.",
  },
  {
    icon: IconDocument,
    title: "Proyek & Riwayat Tetap Aman",
    body: "Draf proposal, temuan pustaka, dan jejak audit tidak berubah selama proses ini.",
  },
  {
    icon: IconShield,
    title: "Berlaku untuk Kedua Peran",
    body: "Mendukung pemulihan akun Pengusul maupun Peninjau institusi.",
  },
] as const;

interface RecoveryLayoutProps {
  children: ReactNode;
}

export function RecoveryLayout({ children }: RecoveryLayoutProps) {
  return (
    <div className="w-full max-w-[1024px] overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest md:grid md:grid-cols-[43%_57%]">
      <aside className="flex flex-col bg-surface-container-low p-6 sm:p-8 md:p-10">
        <div className="mb-8">
          <Brand showMobileTagline />
        </div>
        <h1 className="font-serif text-[22px] font-bold leading-[28px] tracking-[-0.2px] text-on-surface">
          Pemulihan Akses Meja Audit
        </h1>
        <p className="mt-2 max-w-[320px] text-body-md text-on-surface-variant">
          Atur ulang kata sandi akun institusi Anda dengan aman tanpa
          mengganggu proyek pemeriksaan yang sedang berjalan.
        </p>
        <ul className="mt-6 divide-y divide-outline-variant border-y border-outline-variant">
          {RECOVERY_POINTS.map((point) => (
            <li className="flex gap-3 py-3.5" key={point.title}>
              <point.icon className="mt-0.5 size-4 shrink-0 text-primary" />
              <div>
                <p className="text-[11.5px] font-bold leading-4 tracking-[0.2px] text-on-surface">
                  {point.title}
                </p>
                <p className="mt-0.5 text-[11.5px] leading-[17px] text-on-surface-variant">
                  {point.body}
                </p>
              </div>
            </li>
          ))}
        </ul>
        <p className="mt-6 font-mono text-[11px] font-medium leading-[16px] text-on-surface-variant md:mt-auto md:pt-6">
          Simpan otomatis 7 hari · Tidak melatih AI
        </p>
      </aside>
      <section className="flex flex-col justify-center p-6 sm:p-8 md:p-10 lg:p-14">
        {children}
      </section>
    </div>
  );
}
