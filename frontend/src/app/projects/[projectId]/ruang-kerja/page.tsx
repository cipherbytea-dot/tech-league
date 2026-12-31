import type { Metadata } from "next";

import { WorkspaceView } from "@/components/workspace/WorkspaceView";
import { hasValidServerSession } from "@/lib/auth/server-session";
import { parseWorkspaceParams } from "@/lib/workspace/params";

export const metadata: Metadata = {
  title: "Ruang Kerja",
};

interface WorkspacePageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{
    run?: string;
    tab?: string | string[];
    tampilan?: string | string[];
    skenario?: string | string[];
    demo?: string | string[];
  }>;
}

export default async function WorkspacePage({
  params,
  searchParams,
}: WorkspacePageProps) {
  const { projectId } = await params;
  const { run, ...query } = await searchParams;
  const demo =
    process.env.NEXT_PUBLIC_TRACKING_DEMO === "1" &&
    !(await hasValidServerSession());
  const { scenario, tab, view } = parseWorkspaceParams(query);

  return (
    <WorkspaceView
      demo={demo}
      initialTab={tab}
      initialView={view}
      projectId={projectId}
      runId={typeof run === "string" ? run : null}
      scenario={scenario}
    />
  );
}
