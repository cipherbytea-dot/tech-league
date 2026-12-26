"use client";

import { useMemo, useState } from "react";

import {
  createPaginationState,
  paginate,
  syncPaginationState,
  type PageWindow,
  type PaginationState,
} from "./pagination";

export interface PaginationController<T> extends PageWindow<T> {
  setPage: (page: number) => void;
}

export function usePagination<T>(
  items: readonly T[],
  resetKey = "",
): PaginationController<T> {
  const [stored, setStored] = useState<PaginationState>(() =>
    createPaginationState(resetKey),
  );
  const synced = syncPaginationState(stored, resetKey);
  if (synced !== stored) {
    setStored(synced);
  }
  const window = useMemo(
    () => paginate(items, synced.page),
    [items, synced.page],
  );
  return {
    ...window,
    setPage: (page) => setStored({ page, resetKey }),
  };
}
