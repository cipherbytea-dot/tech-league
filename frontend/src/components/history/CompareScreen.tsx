import Link from "next/link";

import { IconArrowLeft, IconDownload } from "@/components/icons";
import type { RevisionDiff } from "@/lib/api/types";

import { CompareChangeList } from "./CompareChangeList";
import { CompareVersionCards } from "./CompareVersionCards";

interface CompareScreenProps {
  projectId: string;
  projectTitle: string;
  schemeName: string;
  diff: RevisionDiff;
  pending: boolean;
  onDownload: () => void;
}

export function CompareScreen({
  projectId,
  projectTitle,
  schemeName,
  diff,
  pending,
  onDownload,
}: CompareScreenProps) {
  const baseVersion = diff.base.version_label ?? "v?";
  const outputVersion = diff.output.version_label ?? "v?";

  return (
    <div className="mx-auto w-full max-w-[1280px] overflow-x-hidden px-page-margin py-gutter-xl">
      <p className="font-mono text-mono-sm text-on-surface-variant">
        {baseVersion} → {outputVersion} · Perbandingan Berkas
      </p>
      <div className="mt-2 flex flex-col gap-gutter-lg lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h1 className="font-serif text-headline-lg text-on-surface sm:text-display-lg">
            Perbandingan Versi Proposal ({baseVersion} → {outputVersion})
          </h1>
          <p className="mt-2 max-w-3xl text-body-md text-on-surface-variant">
            {projectTitle}
            {schemeName.trim() ? ` — ${schemeName}` : ""}. Rincian perubahan
            dari berkas revisi tercatat.
          </p>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <Link
            className="inline-flex items-center justify-center gap-2 rounded-full border border-outline bg-surface-container-lowest px-5 py-2 text-label-md text-primary hover:bg-surface-container-low"
            href={`/projects/${projectId}/riwayat`}
          >
            <IconArrowLeft className="size-4" />
            Kembali ke Riwayat
          </Link>
          <button
            className="inline-flex items-center justify-center gap-2 rounded-full bg-primary px-5 py-2 text-label-md text-on-primary hover:bg-primary-container disabled:opacity-50"
            disabled={pending}
            onClick={onDownload}
            type="button"
          >
            <IconDownload className="size-4" />
            {pending ? "Mengunduh…" : `Unduh Berkas ${outputVersion}`}
          </button>
        </div>
      </div>
      <CompareVersionCards diff={diff} />
      <CompareChangeList diff={diff} />
    </div>
  );
}
