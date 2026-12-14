"use client";

import { useSyncExternalStore } from "react";

function subscribe(callback: () => void) {
  window.addEventListener("popstate", callback);
  return () => window.removeEventListener("popstate", callback);
}

function getSnapshot() {
  return new URLSearchParams(window.location.search).get("demo") === "kosong";
}

function getServerSnapshot() {
  return false;
}

/** Mode demo tanpa proyek untuk memeriksa kondisi kosong. */
export function useDemoEmpty(): boolean {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}
