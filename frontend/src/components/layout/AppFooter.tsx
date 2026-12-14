import { PrivacyDialog } from "@/components/layout/PrivacyDialog";

export function AppFooter() {
  return (
    <footer className="mt-auto border-t border-outline-variant bg-white">
      <div className="mx-auto flex w-full max-w-[1280px] flex-col gap-2 px-page-margin py-4 text-[11px] leading-[18px] tracking-[0.45px] text-on-surface-variant sm:flex-row sm:items-center sm:justify-between lg:px-0">
        <p>
          Proposal Anda tidak dipakai untuk melatih AI. Hasil ini hanya alat
          bantu awal, bukan keputusan resmi pemberi hibah.
        </p>
        <PrivacyDialog />
      </div>
    </footer>
  );
}
