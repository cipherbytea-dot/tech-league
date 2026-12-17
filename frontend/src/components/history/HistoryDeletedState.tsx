import Link from "next/link";

interface HistoryDeletedStateProps {
  title: string;
}

export function HistoryDeletedState({ title }: HistoryDeletedStateProps) {
  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <div className="card-surface p-gutter-lg">
        <h1 className="font-serif text-headline-sm text-on-surface">
          Data Proyek Telah Dihapus
        </h1>
        <p className="mt-gutter-sm text-body-md text-on-surface-variant">
          Seluruh berkas dan riwayat pemeriksaan untuk proyek {title} telah
          dihapus permanen.
        </p>
        <Link
          className="mt-gutter-md inline-flex items-center justify-center rounded-full bg-primary px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
          href="/"
        >
          Kembali ke Beranda
        </Link>
      </div>
    </div>
  );
}
