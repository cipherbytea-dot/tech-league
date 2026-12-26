import assert from "node:assert/strict";
import test from "node:test";

import {
  clampPage,
  createPaginationState,
  PAGE_SIZE,
  pageCountFor,
  paginate,
  syncPaginationState,
} from "@/lib/pagination";

function numbers(total: number): number[] {
  return Array.from({ length: total }, (_, index) => index + 1);
}

test("paginate_membagi_data_sepuluh_per_halaman", () => {
  const items = numbers(25);
  const first = paginate(items, 1);
  assert.equal(PAGE_SIZE, 10);
  assert.deepEqual(first.items, numbers(10));
  assert.equal(first.page, 1);
  assert.equal(first.pageCount, 3);
  assert.equal(first.start, 1);
  assert.equal(first.end, 10);
  assert.equal(first.total, 25);

  const second = paginate(items, 2);
  assert.deepEqual(second.items, [11, 12, 13, 14, 15, 16, 17, 18, 19, 20]);
  assert.equal(second.start, 11);
  assert.equal(second.end, 20);
});

test("paginate_halaman_terakhir_menampilkan_sisa_data", () => {
  const last = paginate(numbers(25), 3);
  assert.deepEqual(last.items, [21, 22, 23, 24, 25]);
  assert.equal(last.page, 3);
  assert.equal(last.start, 21);
  assert.equal(last.end, 25);
});

test("paginate_data_kosong_tidak_punya_halaman", () => {
  const result = paginate([], 1);
  assert.deepEqual(result.items, []);
  assert.equal(result.page, 1);
  assert.equal(result.pageCount, 0);
  assert.equal(result.start, 0);
  assert.equal(result.end, 0);
  assert.equal(result.total, 0);
});

test("paginate_total_tepat_kelipatan_sepuluh_tidak_menambah_halaman", () => {
  const items = numbers(20);
  assert.equal(pageCountFor(20), 2);
  const second = paginate(items, 2);
  assert.equal(second.pageCount, 2);
  assert.equal(second.end, 20);
  assert.deepEqual(second.items, [11, 12, 13, 14, 15, 16, 17, 18, 19, 20]);
  const overflow = paginate(items, 3);
  assert.equal(overflow.page, 2);
  assert.equal(overflow.end, 20);
});

test("paginate_membatasi_nomor_halaman_di_luar_rentang", () => {
  const items = numbers(15);
  assert.equal(paginate(items, 0).page, 1);
  assert.equal(paginate(items, -4).page, 1);
  assert.equal(paginate(items, 99).page, 2);
  assert.equal(clampPage(Number.NaN, 3), 1);
  assert.equal(clampPage(2, 0), 1);
});

test("syncPaginationState_mereset_halaman_saat_filter_berubah", () => {
  const state = syncPaginationState(createPaginationState("all|"), "all|");
  assert.equal(state.page, 1);
  const onPageThree = { ...state, page: 3 };
  assert.equal(
    syncPaginationState(onPageThree, "all|").page,
    3,
  );
  assert.deepEqual(
    syncPaginationState(onPageThree, "submitted|banjir"),
    { page: 1, resetKey: "submitted|banjir" },
  );
});
