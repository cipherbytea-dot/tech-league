import type { Metadata } from "next";

import { ApprovalView } from "@/components/approvals/ApprovalView";
import { parseApprovalParams } from "@/lib/approvals/params";

export const metadata: Metadata = {
  title: "Persetujuan Final",
};

interface ApprovalPageProps {
  params: Promise<{ projectId: string }>;
  searchParams: Promise<{
    run?: string;
    peran?: string | string[];
    skenario?: string | string[];
  }>;
}

export default async function ApprovalPage({
  params,
  searchParams,
}: ApprovalPageProps) {
  const { projectId } = await params;
  const { run, ...query } = await searchParams;
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";
  const { scenario } = parseApprovalParams(query);

  return (
    <ApprovalView
      demo={demo}
      projectId={projectId}
      runId={typeof run === "string" ? run : null}
      scenario={scenario}
    />
  );
}
