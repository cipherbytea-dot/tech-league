"use client";

import Link from "next/link";

import { IconArrowLeft, IconPrint } from "@/components/icons";
import { WorkspaceNoticeBanner } from "@/components/workspace/WorkspaceNoticeBanner";
import { historyHref } from "@/lib/history/links";
import type { HistoryData, HistoryScenario } from "@/lib/history/model";

import { AppendixPaper } from "./AppendixPaper";

interface AppendixScreenProps {
  data: HistoryData;
  projectId: string;
  scenario: HistoryScenario | null;
}

export function AppendixScreen({
  data,
  projectId,
  scenario,
}: AppendixScreenProps) {
  const backHref = historyHref(projectId, scenario);
  const showAuditNotice = data.audit.length === 0 && Boolean(data.auditNotice);
  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl print:max-w-none print:p-0">
      <div className="mb-gutter-md flex flex-wrap items-center justify-between gap-2 print:hidden">
        <Link
          className="inline-flex items-center gap-2 rounded-full border border-outline-variant px-4 py-2 text-label-lg text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
          href={backHref}
        >
          <IconArrowLeft className="size-4" />
          Kembali ke Riwayat
        </Link>
        <button
          className="inline-flex items-center gap-2 rounded-full bg-primary px-4 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
          onClick={() => window.print()}
          type="button"
        >
          <IconPrint className="size-4" />
          Cetak / Simpan sebagai PDF
        </button>
      </div>
      {showAuditNotice ? (
        <div className="mb-gutter-md print:hidden">
          <WorkspaceNoticeBanner
            message={`${data.auditNotice ?? ""} Lampiran hanya memuat data yang tersedia dari server.`}
            tone="warning"
          />
        </div>
      ) : null}
      <AppendixPaper appendix={data.appendix} />
    </div>
  );
}
