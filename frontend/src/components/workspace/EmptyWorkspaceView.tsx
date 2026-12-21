import Link from "next/link";

import { IconFolderOpen } from "@/components/icons";

/**
 * Empty state Ruang Kerja untuk akun yang belum punya proyek. Mengikuti pola
 * Beranda kosong: satu penjelasan singkat dan satu ajakan membuat proyek.
 */
export function EmptyWorkspaceView() {
  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <section className="card-surface px-gutter-lg py-8 text-center">
        <div className="mx-auto max-w-[768px]">
          <span className="mx-auto flex size-12 items-center justify-center rounded-md border border-outline-variant bg-surface-container-low">
            <IconFolderOpen className="size-6 text-primary" />
          </span>
          <h1 className="mt-6 font-serif text-[22px] font-bold leading-[28px] tracking-[-0.3px]">
            Belum Ada Proyek
          </h1>
          <p className="mx-auto mt-1 max-w-[560px] text-body-md text-on-surface-variant">
            Ruang Kerja berisi pemeriksaan proposal Anda. Buat proyek pertama,
            lalu jalankan pemeriksaan untuk melihat temuan, daftar pustaka, dan
            rencana kerja di sini.
          </p>
          <Link
            className="mt-6 inline-flex items-center gap-2 rounded bg-primary px-[22px] py-[9px] text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
            href="/projects/new"
          >
            <span aria-hidden="true" className="text-[16px] leading-none">
              +
            </span>
            Buat Proyek
          </Link>
        </div>
      </section>
    </div>
  );
}
