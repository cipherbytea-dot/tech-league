import type { Metadata } from "next";

import { LiveTrackingView } from "@/components/tracking/LiveTrackingView";
import { hasValidServerSession } from "@/lib/auth/server-session";

export const metadata: Metadata = {
  title: "Pelacakan Pemeriksaan",
};

interface TrackingPageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{ run?: string }>;
}

export default async function TrackingPage({
  params,
  searchParams,
}: TrackingPageProps) {
  const { projectId } = await params;
  const { run } = await searchParams;
  const demo =
    process.env.NEXT_PUBLIC_TRACKING_DEMO === "1" &&
    !(await hasValidServerSession());

  return (
    <LiveTrackingView demo={demo} projectId={projectId} runId={run ?? null} />
  );
}
