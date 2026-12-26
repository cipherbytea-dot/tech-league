import { listRunFindings } from "@/lib/api/findings";
import type { Finding, Paginated } from "@/lib/api/types";

export const FINDINGS_PAGE_LIMIT = 100;

export interface FindingPageQuery {
  runId: string;
  limit: number;
  offset: number;
}

export type FindingPageFetcher = (
  query: FindingPageQuery,
) => Promise<Paginated<Finding>>;

/**
 * Memuat seluruh rincian temuan per halaman agar bukti di layar persetujuan
 * tidak terpotong pada batas maksimum satu permintaan.
 */
export async function loadRunFindingDetails(
  runId: string,
  fetchPage: FindingPageFetcher = listRunFindings,
): Promise<Finding[]> {
  const items: Finding[] = [];
  let offset = 0;
  for (;;) {
    const page = await fetchPage({
      limit: FINDINGS_PAGE_LIMIT,
      offset,
      runId,
    });
    items.push(...page.items);
    offset += page.items.length;
    if (page.items.length === 0 || offset >= page.total) {
      return items;
    }
  }
}
