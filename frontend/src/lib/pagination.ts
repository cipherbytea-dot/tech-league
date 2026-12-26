export const PAGE_SIZE = 10;

export interface PageWindow<T> {
  items: T[];
  page: number;
  pageCount: number;
  start: number;
  end: number;
  total: number;
}

export interface PaginationState {
  page: number;
  resetKey: string;
}

export function createPaginationState(resetKey = ""): PaginationState {
  return { page: 1, resetKey };
}

export function pageCountFor(
  total: number,
  pageSize: number = PAGE_SIZE,
): number {
  if (total <= 0) {
    return 0;
  }
  return Math.ceil(total / pageSize);
}

export function clampPage(page: number, pageCount: number): number {
  if (pageCount <= 0) {
    return 1;
  }
  const whole = Number.isFinite(page) ? Math.trunc(page) : 1;
  return Math.min(Math.max(whole, 1), pageCount);
}

export function paginate<T>(
  items: readonly T[],
  page: number,
  pageSize: number = PAGE_SIZE,
): PageWindow<T> {
  const total = items.length;
  const pageCount = pageCountFor(total, pageSize);
  const current = clampPage(page, pageCount);
  const offset = (current - 1) * pageSize;
  const slice = items.slice(offset, offset + pageSize);
  return {
    items: slice,
    page: current,
    pageCount,
    start: total === 0 ? 0 : offset + 1,
    end: offset + slice.length,
    total,
  };
}

export function syncPaginationState(
  state: PaginationState,
  resetKey: string,
): PaginationState {
  return state.resetKey === resetKey ? state : { page: 1, resetKey };
}
