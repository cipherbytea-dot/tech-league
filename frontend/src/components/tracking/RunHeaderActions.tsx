import Link from "next/link";

import { IconChevronRight, IconDownload } from "@/components/icons";

type HeaderMode = "tracking" | "workspace";

interface RunHeaderActionsProps {
  active: boolean;
  mode: HeaderMode;
  projectId: string;
  runId?: string | null;
  terminal: boolean;
}

const PRIMARY_LINK_CLASS =
  "inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container";

const SECONDARY_BUTTON_CLASS =
  "inline-flex items-center gap-2 rounded-full border border-outline-variant px-5 py-2 text-label-lg text-on-surface-variant disabled:cursor-not-allowed disabled:opacity-60";

const COMING_SOON_TITLE =
  "Laporan tersedia setelah pemeriksaan selesai.";

export function RunHeaderActions({
  active,
  mode,
  projectId,
  runId,
  terminal,
}: RunHeaderActionsProps) {
  const trackingHref = `/projects/${projectId}/pemeriksaan${
    runId ? `?run=${runId}` : ""
  }`;

  return (
    <>
      <button
        className={SECONDARY_BUTTON_CLASS}
        disabled
        title={COMING_SOON_TITLE}
        type="button"
      >
        {mode === "workspace" ? (
          <>
            <IconDownload className="size-4" />
            Ekspor Laporan
          </>
        ) : (
          "Pratinjau Selesai"
        )}
      </button>

      {mode === "workspace" && active ? (
        <Link className={PRIMARY_LINK_CLASS} href={trackingHref}>
          Pelacakan Langsung
          <IconChevronRight className="size-4" />
        </Link>
      ) : null}

      {mode === "workspace" && terminal ? (
        <Link
          className={PRIMARY_LINK_CLASS}
          href={`/projects/${projectId}/persetujuan`}
        >
          Lanjut ke Persetujuan
          <IconChevronRight className="size-4" />
        </Link>
      ) : null}

      {mode === "tracking" ? (
        <Link
          className={PRIMARY_LINK_CLASS}
          href={`/projects/${projectId}/ruang-kerja`}
        >
          Buka Ruang Kerja
          <IconChevronRight className="size-4" />
        </Link>
      ) : null}
    </>
  );
}
