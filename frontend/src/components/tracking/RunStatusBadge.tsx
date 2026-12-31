import type { RunStatus } from "@/lib/api/types";
import {
  RUN_STATUS_LABELS,
  RUN_STATUS_TONES,
} from "@/lib/tracking/labels";

import { StatusBadge } from "./StatusBadge";

interface RunStatusBadgeProps {
  status: RunStatus | null;
  llmDegraded?: boolean;
}

export function RunStatusBadge({
  status,
  llmDegraded = false,
}: RunStatusBadgeProps) {
  if (!status && !llmDegraded) {
    return null;
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {status ? (
        <StatusBadge
          key={`${status}-${RUN_STATUS_TONES[status]}`}
          showDot
          tone={RUN_STATUS_TONES[status]}
        >
          {RUN_STATUS_LABELS[status]}
        </StatusBadge>
      ) : null}
      {llmDegraded ? (
        <StatusBadge tone="warning">Mode tanpa model AI</StatusBadge>
      ) : null}
    </div>
  );
}
