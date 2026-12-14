import Link from "next/link";

export function HomeHeader() {
  return (
    <header className="flex flex-col gap-gutter-md border-b border-outline-variant pb-6 sm:flex-row sm:items-end sm:justify-between sm:gap-gutter-lg">
      <div>
        <h1 className="font-serif text-[28px] font-bold leading-[34px] tracking-[-0.02em]">
          Proposal Saya
        </h1>
        <p className="mt-1 text-[14px] leading-[21px] text-on-surface-variant">
          Lihat hasil pemeriksaan format, daftar pustaka, dan batas waktu sebelum
          proposal dikirim.
        </p>
      </div>
      <Link
        className="inline-flex shrink-0 items-center gap-2 self-start rounded bg-primary px-4 py-[9px] text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container sm:self-auto"
        href="/projects/new"
      >
        <span aria-hidden="true" className="text-[16px] leading-none">
          +
        </span>
        Buat Proyek Baru
      </Link>
    </header>
  );
}
