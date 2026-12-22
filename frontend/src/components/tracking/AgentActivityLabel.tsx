import type { PlanStep, RunStatus } from "@/lib/api/types";
import { activityLabelText } from "@/lib/tracking/activity";

interface AgentActivityLabelProps {
  plan: PlanStep[];
  status: RunStatus | null;
}

export function AgentActivityLabel({
  plan,
  status,
}: AgentActivityLabelProps) {
  const text = activityLabelText(plan, status);
  if (!text) {
    return null;
  }

  return (
    <p
      aria-live="polite"
      className="activity-label activity-glow"
      data-text={text}
    >
      {text}
    </p>
  );
}
