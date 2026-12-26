import type { StatusTone } from "@/lib/tracking/labels";

import { TONE_BANNER } from "./tone";

interface WorkspaceNoticeBannerProps {
  message: string;
  tone: StatusTone;
  onDismiss?: () => void;
}

export function WorkspaceNoticeBanner({
  message,
  tone,
  onDismiss,
}: WorkspaceNoticeBannerProps) {
  return (
    <div
      className={`animate-slide-in-8 flex flex-col gap-2 rounded-md border px-gutter-md py-3 text-body-sm sm:flex-row sm:items-center sm:justify-between ${TONE_BANNER[tone]}`}
      role={tone === "error" ? "alert" : "status"}
    >
      <p className="min-w-0">{message}</p>
      {onDismiss ? (
        <button
          className="shrink-0 self-start rounded-sm border border-current px-2 py-1 text-label-sm transition-colors duration-100 ease-out hover:bg-surface-container-lowest sm:self-auto"
          onClick={onDismiss}
          type="button"
        >
          Tutup
        </button>
      ) : null}
    </div>
  );
}
