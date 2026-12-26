import type { CSSProperties } from "react";

export const STAGGER_STEP_MS = 30;
export const STAGGER_MAX_STEPS = 5;
export const REDUCED_MOTION_QUERY = "(prefers-reduced-motion: reduce)";

/**
 * Menghitung jeda stagger kartu langkah, dibatasi agar daftar panjang tidak
 * menunda kemunculan terlalu lama.
 */
export function staggerDelayMs(index: number): number {
  return Math.min(Math.max(index, 0), STAGGER_MAX_STEPS) * STAGGER_STEP_MS;
}

export function staggerStyle(index: number): CSSProperties {
  return { animationDelay: `${staggerDelayMs(index)}ms` };
}

/** Memilih perilaku gulir sesuai preferensi pengguna. */
export function scrollBehaviorFor(reducedMotion: boolean): ScrollBehavior {
  return reducedMotion ? "auto" : "smooth";
}

export function prefersReducedMotion(): boolean {
  if (
    typeof window === "undefined" ||
    typeof window.matchMedia !== "function"
  ) {
    return false;
  }
  return window.matchMedia(REDUCED_MOTION_QUERY).matches;
}
