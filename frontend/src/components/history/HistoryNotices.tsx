import { WorkspaceNoticeBanner } from "@/components/workspace/WorkspaceNoticeBanner";
import type { HistoryNotice } from "@/lib/history/useHistory";

interface HistoryNoticesProps {
  notice: HistoryNotice | null;
  onDismiss: () => void;
}

export function HistoryNotices({ notice, onDismiss }: HistoryNoticesProps) {
  if (!notice) {
    return null;
  }
  return (
    <div className="mt-gutter-md">
      <WorkspaceNoticeBanner
        message={notice.message}
        onDismiss={onDismiss}
        tone={notice.tone}
      />
    </div>
  );
}
