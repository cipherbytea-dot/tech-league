import type { ReactNode } from "react";

import type { StatusTone } from "@/lib/tracking/labels";

const TONE_CLASSES: Record<StatusTone, string> = {
  neutral:
    "border-outline-variant bg-surface-container-low text-on-surface-variant",
  primary:
    "border-primary-container bg-primary-container text-on-primary-container",
  success: "border-success bg-success-container text-on-success-container",
  warning: "border-warning bg-warning-container text-on-warning-container",
  error: "border-error bg-error-container text-on-error-container",
};

interface StatusBadgeProps {
  children: ReactNode;
  tone: StatusTone;
  showDot?: boolean;
  className?: string;
}

export function StatusBadge({
  children,
  tone,
  showDot = false,
  className = "",
}: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-sm border px-2 py-1 text-label-md ${TONE_CLASSES[tone]} ${className}`}
    >
      {showDot ? (
        <span
          aria-hidden="true"
          className="animate-soft-pulse size-1.5 rounded-full bg-current"
        />
      ) : null}
      <span className="animate-fade-in" key={tone}>
        {children}
      </span>
    </span>
  );
}
