import { PrivacyDialog } from "@/components/layout/PrivacyDialog";

export function AppFooter() {
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return (
    <footer className="mt-auto border-t border-outline-variant bg-surface">
      <div className="mx-auto flex max-w-[1280px] flex-col gap-2 px-page-margin py-gutter-md text-body-sm text-on-surface-variant sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-col gap-1">
          <p>
            Hasil ini alat bantu pemeriksaan awal, bukan keputusan resmi lembaga
            pemberi hibah.
          </p>
          {demo ? (
            <p className="text-label-sm uppercase tracking-[0.12em] text-on-surface-variant">
              Mode demo · data sintetis
            </p>
          ) : null}
        </div>
        <PrivacyDialog />
      </div>
    </footer>
  );
}
