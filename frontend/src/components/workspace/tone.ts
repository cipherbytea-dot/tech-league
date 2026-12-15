import type { StatusTone } from "@/lib/tracking/labels";

export const TONE_TEXT: Record<StatusTone, string> = {
  error: "text-error",
  neutral: "text-on-surface-variant",
  primary: "text-primary",
  success: "text-success",
  warning: "text-warning",
};

export const TONE_BANNER: Record<StatusTone, string> = {
  error: "border-error bg-error-container text-on-error-container",
  neutral: "border-outline-variant bg-surface-container-low text-on-surface-variant",
  primary: "border-primary-container bg-primary-container text-on-primary-container",
  success: "border-success bg-success-container text-on-success-container",
  warning: "border-warning bg-warning-container text-on-warning-container",
};
