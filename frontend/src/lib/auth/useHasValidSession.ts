"use client";

import { useSyncExternalStore } from "react";

import { isTokenValid } from "@/lib/auth/token";

function subscribe(onStoreChange: () => void): () => void {
  window.addEventListener("storage", onStoreChange);
  window.addEventListener("focus", onStoreChange);
  document.addEventListener("visibilitychange", onStoreChange);
  return () => {
    window.removeEventListener("storage", onStoreChange);
    window.removeEventListener("focus", onStoreChange);
    document.removeEventListener("visibilitychange", onStoreChange);
  };
}

function getSnapshot(): boolean {
  return isTokenValid();
}

function getServerSnapshot(): boolean {
  return false;
}

/** Status sesi untuk komponen klien; render server selalu dianggap tamu. */
export function useHasValidSession(): boolean {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}
