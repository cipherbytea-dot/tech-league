import type { Metadata } from "next";

import { HistoryView } from "@/components/history/HistoryView";

export const metadata: Metadata = {
  title: "Riwayat Versi",
};

interface HistoryPageProps {
  params: Promise<{ projectId: string }>;
}

export default async function HistoryPage({ params }: HistoryPageProps) {
  const { projectId } = await params;
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return <HistoryView demo={demo} projectId={projectId} />;
}
