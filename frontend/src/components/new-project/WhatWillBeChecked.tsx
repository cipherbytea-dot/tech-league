import type { ComponentType, SVGProps } from "react";

import {
  IconDocument,
  IconHash,
  IconQuote,
  IconShield,
  IconSliders,
} from "@/components/icons";

interface CheckedItem {
  icon: ComponentType<SVGProps<SVGSVGElement>>;
  title: string;
  description: string;
}

const ITEMS: CheckedItem[] = [
  {
    description:
      "Margin, jenis huruf, spasi, dan kelengkapan bagian wajib.",
    icon: IconDocument,
    title: "Format & Batas Halaman",
  },
  {
    description:
      "Total anggaran, durasi jadwal, jumlah tim, dan kesamaan judul.",
    icon: IconHash,
    title: "Konsistensi Angka & Data",
  },
  {
    description:
      "Dicek berlapis ke Crossref, OpenAlex, DOAJ, dan status penarikan artikel.",
    icon: IconQuote,
    title: "Keaslian Daftar Pustaka",
  },
  {
    description:
      "Tidak ada berkas yang diubah atau dikirim tanpa persetujuan Anda.",
    icon: IconShield,
    title: "Kendali Penuh di Tangan Anda",
  },
];

export function WhatWillBeChecked() {
  return (
    <section className="card-surface p-gutter-lg">
      <div className="flex items-center justify-between gap-gutter-sm">
        <h2 className="font-serif text-title-lg text-primary">
          Yang Akan Diperiksa
        </h2>
        <IconSliders className="size-4 text-on-surface-variant" />
      </div>
      <ul className="mt-gutter-md space-y-gutter-md">
        {ITEMS.map((item) => (
          <li className="flex gap-3" key={item.title}>
            <item.icon className="mt-0.5 size-4 shrink-0 text-primary" />
            <div>
              <p className="text-title-md text-on-surface">{item.title}</p>
              <p className="mt-0.5 text-body-sm text-on-surface-variant">
                {item.description}
              </p>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
