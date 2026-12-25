import assert from "node:assert/strict";
import test from "node:test";

import type { Finding, Paginated } from "@/lib/api/types";

import {
  FINDINGS_PAGE_LIMIT,
  loadRunFindingDetails,
  type FindingPageQuery,
} from "./findingDetails";

function finding(id: string): Finding {
  return {
    code: `KODE_${id}`,
    confidence: "pasti",
    description: "Temuan sintetis.",
    evidence: {
      draft_locator: null,
      draft_page: 1,
      excerpt: "Kutipan sintetis.",
      guide_page: 1,
    },
    id,
    proposal: null,
    severity: "catatan",
    status: "open",
    title: "Temuan sintetis",
  };
}

function page(
  items: Finding[],
  total: number,
  limit: number,
  offset: number,
): Paginated<Finding> {
  return { items, limit, offset, total };
}

test("loadRunFindingDetails_memuat_semua_halaman_sampai_total", async () => {
  const queries: FindingPageQuery[] = [];
  const all = [finding("f-1"), finding("f-2"), finding("f-3")];
  const result = await loadRunFindingDetails("run-1", async (query) => {
    queries.push(query);
    if (query.offset === 0) {
      return page(all.slice(0, 2), 3, query.limit, 0);
    }
    return page(all.slice(2), 3, query.limit, query.offset);
  });

  assert.deepEqual(
    result.map((item) => item.id),
    ["f-1", "f-2", "f-3"],
  );
  assert.deepEqual(queries, [
    { limit: FINDINGS_PAGE_LIMIT, offset: 0, runId: "run-1" },
    { limit: FINDINGS_PAGE_LIMIT, offset: 2, runId: "run-1" },
  ]);
});

test("loadRunFindingDetails_berhenti_saat_daftar_kosong", async () => {
  let calls = 0;
  const result = await loadRunFindingDetails("run-1", async (query) => {
    calls += 1;
    return page([], 5, query.limit, query.offset);
  });

  assert.deepEqual(result, []);
  assert.equal(calls, 1);
});

test("loadRunFindingDetails_meneruskan_galat_agar_pemanggil_bisa_jatuh_lunak", async () => {
  await assert.rejects(
    loadRunFindingDetails("run-1", async () => {
      throw new Error("jaringan gagal");
    }),
    /jaringan gagal/,
  );
});
