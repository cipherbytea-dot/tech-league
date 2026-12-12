import type { Metadata } from "next";

import { WorkspaceView } from "@/components/workspace/WorkspaceView";

export const metadata: Metadata = {
  title: "Ruang Kerja",
};

interface WorkspacePageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{ run?: string }>;
}

export default async function WorkspacePage({
  params,
  searchParams,
}: WorkspacePageProps) {
  const { projectId } = await params;
  const { run } = await searchParams;
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return <WorkspaceView demo={demo} projectId={projectId} runId={run ?? null} />;
}
