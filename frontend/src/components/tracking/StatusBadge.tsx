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

const LANDING_TONE_CLASSES: Record<StatusTone, string> = {
  neutral: "border-transparent bg-landing-surface text-landing-muted",
  primary: "border-transparent bg-landing-surface text-landing-cobalt",
  success: "border-transparent bg-landing-verified-bg text-landing-verified",
  warning: "border-transparent bg-landing-review-bg text-landing-review",
  error: "border-transparent bg-landing-issue-bg text-landing-issue",
};

type StatusBadgeVariant = "default" | "landing";

interface StatusBadgeProps {
  children: ReactNode;
  tone: StatusTone;
  showDot?: boolean;
  className?: string;
  variant?: StatusBadgeVariant;
}

export function StatusBadge({
  children,
  tone,
  showDot = false,
  className = "",
  variant = "default",
}: StatusBadgeProps) {
  const base =
    variant === "landing"
      ? "inline-flex items-center gap-1.5 rounded-[4px] border px-2.5 py-1 text-sm font-semibold leading-[1.4]"
      : "inline-flex items-center gap-1.5 rounded-sm border px-2 py-1 text-label-md";
  const toneClass =
    variant === "landing" ? LANDING_TONE_CLASSES[tone] : TONE_CLASSES[tone];

  return (
    <span className={`${base} ${toneClass} ${className}`}>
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
