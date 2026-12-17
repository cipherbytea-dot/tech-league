import type { Metadata } from "next";

import { CompareView } from "@/components/history/CompareView";
import { parseHistoryRole } from "@/lib/history/params";

export const metadata: Metadata = {
  title: "Bandingkan Versi",
};

interface ComparePageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{
    revision?: string | string[];
    peran?: string | string[];
  }>;
}

export default async function ComparePage({
  params,
  searchParams,
}: ComparePageProps) {
  const { projectId } = await params;
  const { revision, peran } = await searchParams;
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return (
    <CompareView
      demo={demo}
      demoRole={parseHistoryRole(peran)}
      projectId={projectId}
      revisionId={typeof revision === "string" ? revision : null}
    />
  );
}
