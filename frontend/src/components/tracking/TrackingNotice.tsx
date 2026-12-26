import { IconAlert, IconClock } from "@/components/icons";

interface TrackingNoticeProps {
  kind: "loading" | "error" | "empty";
  message?: string;
  onRetry?: () => void;
}

export function TrackingNotice({
  kind,
  message,
  onRetry,
}: TrackingNoticeProps) {
  if (kind === "loading") {
    return (
      <section
        aria-busy="true"
        aria-label="Memuat pelacakan pemeriksaan"
        className="card-surface animate-slide-in-8 space-y-3 p-gutter-lg"
      >
        <p className="text-title-md">Menyiapkan pelacakan pemeriksaan…</p>
        <p className="text-body-md text-on-surface-variant">
          Rencana kerja dan jejak alat akan muncul di sini.
        </p>
        <div aria-hidden="true" className="space-y-2 pt-2">
          <div className="skeleton h-3 w-2/3" />
          <div className="skeleton h-3 w-full" />
          <div className="skeleton h-3 w-5/6" />
        </div>
      </section>
    );
  }

  if (kind === "error") {
    return (
      <section
        className="card-surface animate-slide-in-8 flex flex-col gap-gutter-md p-gutter-lg sm:flex-row sm:items-start"
        role="alert"
      >
        <span className="animate-float-soft flex size-10 shrink-0 items-center justify-center rounded-md bg-error-container text-on-error-container">
          <IconAlert className="size-5" />
        </span>
        <div className="min-w-0 flex-1">
          <h2 className="text-title-md">Pelacakan tidak dapat dimuat</h2>
          <p className="mt-1 text-body-md text-on-surface-variant">
            {message ?? "Terjadi galat saat memuat pemeriksaan."}
          </p>
        </div>
        {onRetry ? (
          <button
            className="shrink-0 self-start rounded-full bg-primary px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
            onClick={onRetry}
            type="button"
          >
            Coba lagi
          </button>
        ) : null}
      </section>
    );
  }

  return (
    <section className="card-surface animate-slide-in-8 flex flex-col gap-gutter-md p-gutter-lg sm:flex-row sm:items-start">
      <span className="animate-float-soft flex size-10 shrink-0 items-center justify-center rounded-md bg-secondary-container text-on-secondary-container">
        <IconClock className="size-5" />
      </span>
      <div className="min-w-0 flex-1">
        <h2 className="text-title-md">Belum ada pemeriksaan</h2>
        <p className="mt-1 text-body-md text-on-surface-variant">
          {message ??
            "Jalankan pemeriksaan dari Ruang Kerja untuk melihat rencana kerja dan jejak alat."}
        </p>
      </div>
    </section>
  );
}
