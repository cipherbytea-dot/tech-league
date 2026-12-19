import { WorkspaceNoticeBanner } from "@/components/workspace/WorkspaceNoticeBanner";
import type { ApprovalNotice } from "@/lib/approvals/model";

interface ApprovalNoticesProps {
  notice: ApprovalNotice | null;
  contextNotice: string | null;
  onDismissNotice: () => void;
}

export function ApprovalNotices({
  notice,
  contextNotice,
  onDismissNotice,
}: ApprovalNoticesProps) {
  if (!notice && !contextNotice) {
    return null;
  }
  return (
    <div className="mt-gutter-md space-y-gutter-sm">
      {notice ? (
        <WorkspaceNoticeBanner
          message={notice.message}
          onDismiss={onDismissNotice}
          tone={notice.tone}
        />
      ) : null}
      {contextNotice ? (
        <WorkspaceNoticeBanner message={contextNotice} tone="neutral" />
      ) : null}
    </div>
  );
}
