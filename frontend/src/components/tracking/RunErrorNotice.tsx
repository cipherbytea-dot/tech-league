import { IconAlert } from "@/components/icons";
import type { RunError } from "@/lib/api/types";

interface RunErrorNoticeProps {
  error: RunError;
  onRetry?: () => void;
}

export function RunErrorNotice({ error, onRetry }: RunErrorNoticeProps) {
  return (
    <div
      className="card-surface animate-slide-in-8 flex flex-col gap-gutter-md p-gutter-md sm:flex-row sm:items-start"
      role="alert"
    >
      <IconAlert className="size-5 shrink-0 text-error" />
      <div className="min-w-0 flex-1">
        <p className="text-title-md">Pemeriksaan terhenti</p>
        <p className="mt-1 text-body-md text-on-surface-variant">
          {error.message}
        </p>
        <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
          Kode: {error.code}
        </p>
      </div>
      {onRetry ? (
        <button
          className="shrink-0 self-start rounded-full border border-outline px-5 py-2 text-label-lg transition-colors duration-100 ease-out hover:bg-surface-container-low"
          onClick={onRetry}
          type="button"
        >
          Muat ulang
        </button>
      ) : null}
    </div>
  );
}
