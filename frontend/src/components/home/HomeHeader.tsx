import Link from "next/link";

export function HomeHeader() {
  return (
    <header className="flex flex-col gap-gutter-md border-b border-outline-variant pb-gutter-lg sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="font-serif text-display-lg-mobile sm:text-display-lg">
          Proposal Saya
        </h1>
        <p className="mt-1 text-body-md text-on-surface-variant">
          Lihat hasil pemeriksaan format, daftar pustaka, dan batas waktu sebelum
          proposal dikirim.
        </p>
      </div>
      <Link
        className="inline-flex shrink-0 items-center gap-2 self-start rounded-full bg-primary px-5 py-2.5 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container sm:self-auto"
        href="/projects/new"
      >
        <span aria-hidden="true" className="text-[18px] leading-none">
          +
        </span>
        Buat Proyek Baru
      </Link>
    </header>
  );
}
