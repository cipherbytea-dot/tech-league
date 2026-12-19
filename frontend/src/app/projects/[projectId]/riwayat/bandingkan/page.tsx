import type { Metadata } from "next";

import { CompareView } from "@/components/history/CompareView";

export const metadata: Metadata = {
  title: "Bandingkan Versi",
};

interface ComparePageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{
    revision?: string | string[];
  }>;
}

export default async function ComparePage({
  params,
  searchParams,
}: ComparePageProps) {
  const { projectId } = await params;
  const { revision } = await searchParams;
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return (
    <CompareView
      demo={demo}
      projectId={projectId}
      revisionId={typeof revision === "string" ? revision : null}
    />
  );
}
