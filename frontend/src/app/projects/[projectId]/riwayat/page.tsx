import type { Metadata } from "next";

import { HistoryView } from "@/components/history/HistoryView";
import { parseHistoryParams, type HistoryQuery } from "@/lib/history/params";

export const metadata: Metadata = {
  title: "Riwayat",
};

interface HistoryPageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<HistoryQuery>;
}

export default async function HistoryPage({
  params,
  searchParams,
}: HistoryPageProps) {
  const { projectId } = await params;
  const query = await searchParams;
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";
  const parsed = parseHistoryParams(query);

  return (
    <HistoryView
      demo={demo}
      params={parsed}
      projectId={projectId}
      scenario={parsed.scenario}
    />
  );
}
