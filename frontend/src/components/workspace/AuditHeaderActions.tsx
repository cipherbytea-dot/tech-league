import Link from "next/link";

import {
  IconChevronRight,
  IconDownload,
  IconRefresh,
} from "@/components/icons";

interface AuditHeaderActionsProps {
  projectId: string;
  offline: boolean;
  onReviewFormat: () => void;
  onReverify: () => void;
  reverifying: boolean;
}

const PRIMARY_CLASS =
  "inline-flex items-center justify-center gap-2 rounded-full bg-primary px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60";

const SECONDARY_CLASS =
  "inline-flex items-center justify-center gap-2 rounded-full border border-outline-variant px-5 py-2 text-label-lg text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed";

const EXPORT_TITLE = "Laporan tersedia setelah pemeriksaan selesai.";

export function AuditHeaderActions({
  projectId,
  offline,
  onReviewFormat,
  onReverify,
  reverifying,
}: AuditHeaderActionsProps) {
  if (offline) {
    return (
      <>
        <button
          className={SECONDARY_CLASS}
          onClick={onReviewFormat}
          type="button"
        >
          Tinjau Format Dulu
        </button>
        <button
          className={PRIMARY_CLASS}
          disabled={reverifying}
          onClick={onReverify}
          type="button"
        >
          <IconRefresh className="size-4" />
          {reverifying ? "Mengantrekan..." : "Coba Cek Ulang Pustaka"}
        </button>
      </>
    );
  }

  return (
    <>
      <button
        className={SECONDARY_CLASS}
        disabled
        title={EXPORT_TITLE}
        type="button"
      >
        <IconDownload className="size-4" />
        Ekspor Laporan
      </button>
      <Link
        className={PRIMARY_CLASS}
        href={`/projects/${projectId}/persetujuan`}
      >
        Lanjut ke Persetujuan
        <IconChevronRight className="size-4" />
      </Link>
    </>
  );
}
