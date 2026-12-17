import type { Metadata } from "next";

import { HistoryView } from "@/components/history/HistoryView";
import { parseHistoryRole } from "@/lib/history/params";

export const metadata: Metadata = {
  title: "Riwayat Versi",
};

interface HistoryPageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{ peran?: string | string[] }>;
}

export default async function HistoryPage({
  params,
  searchParams,
}: HistoryPageProps) {
  const { projectId } = await params;
  const { peran } = await searchParams;
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return (
    <HistoryView
      demo={demo}
      demoRole={parseHistoryRole(peran)}
      projectId={projectId}
    />
  );
}
