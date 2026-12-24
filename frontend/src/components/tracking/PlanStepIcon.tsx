import {
  IconCheckCircle,
  IconCircle,
  IconProgress,
  IconSkip,
} from "@/components/icons";
import type { PlanStepStatus } from "@/lib/api/types";

interface PlanStepIconProps {
  status: PlanStepStatus;
  className?: string;
}

export function PlanStepIcon({ status, className = "" }: PlanStepIconProps) {
  if (status === "done") {
    return <IconCheckCircle className={`text-success ${className}`} />;
  }
  if (status === "running") {
    return (
      <IconProgress
        className={`animate-soft-pulse text-primary ${className}`}
      />
    );
  }
  if (status === "skipped") {
    return <IconSkip className={`text-on-surface-variant ${className}`} />;
  }
  return <IconCircle className={`text-on-surface-variant ${className}`} />;
}
