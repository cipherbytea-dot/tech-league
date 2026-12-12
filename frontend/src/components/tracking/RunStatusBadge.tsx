import type { RunStatus } from "@/lib/api/types";
import {
  RUN_STATUS_LABELS,
  RUN_STATUS_TONES,
} from "@/lib/tracking/labels";

import { StatusBadge } from "./StatusBadge";

interface RunStatusBadgeProps {
  status: RunStatus | null;
}

export function RunStatusBadge({ status }: RunStatusBadgeProps) {
  if (!status) {
    return null;
  }

  return (
    <StatusBadge showDot tone={RUN_STATUS_TONES[status]}>
      {RUN_STATUS_LABELS[status]}
    </StatusBadge>
  );
}
