import Link from "next/link";

import { IconArrowLeft } from "@/components/icons";
import { WorkspaceNoticeBanner } from "@/components/workspace/WorkspaceNoticeBanner";
import { historyHref } from "@/lib/history/links";
import type {
  ComparisonView,
  HistoryData,
  HistoryScenario,
} from "@/lib/history/model";

import { ComparisonChangeCard } from "./ComparisonChangeCard";
import { ComparisonHeader } from "./ComparisonHeader";
import { ComparisonVersions } from "./ComparisonVersions";

interface ComparisonScreenProps {
  data: HistoryData;
  comparison: ComparisonView | null;
  projectId: string;
  scenario: HistoryScenario | null;
  downloading: boolean;
  onDownloadFinal: () => void;
}

export function ComparisonScreen({
  data,
  comparison,
  projectId,
  scenario,
  downloading,
  onDownloadFinal,
}: ComparisonScreenProps) {
  if (!comparison) {
    return (
      <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
        <h1 className="font-serif text-display-lg-mobile sm:text-display-lg">
          Perbandingan Versi Proposal
        </h1>
        <div className="card-surface mt-gutter-lg p-gutter-lg text-body-md text-on-surface-variant">
          Belum ada dua versi yang dapat dibandingkan untuk proyek ini.
        </div>
        <Link
          className="mt-gutter-md inline-flex items-center gap-2 rounded-full border border-outline-variant px-4 py-2 text-label-lg text-on-surface-variant hover:bg-surface-container-low"
          href={historyHref(projectId, scenario)}
        >
          <IconArrowLeft className="size-4" />
          Kembali ke Riwayat
        </Link>
      </div>
    );
  }
  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <ComparisonHeader
        comparison={comparison}
        data={data}
        downloading={downloading}
        onDownloadFinal={onDownloadFinal}
        projectId={projectId}
        scenario={scenario}
      />
      {comparison.notice ? (
        <div className="mt-gutter-md">
          <WorkspaceNoticeBanner message={comparison.notice} tone="warning" />
        </div>
      ) : null}
      <ComparisonVersions comparison={comparison} />
      <div className="mt-gutter-md space-y-gutter-md">
        {comparison.changes.length > 0 ? (
          comparison.changes.map((change) => (
            <ComparisonChangeCard change={change} key={change.id} />
          ))
        ) : (
          <div className="card-surface p-gutter-lg text-body-sm text-on-surface-variant">
            Tidak ada perubahan rinci yang dapat ditampilkan untuk pasangan
            versi ini.
          </div>
        )}
      </div>
    </div>
  );
}
