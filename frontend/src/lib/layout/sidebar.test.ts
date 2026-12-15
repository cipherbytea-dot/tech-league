import assert from "node:assert/strict";
import test from "node:test";

import {
  initialsOf,
  readSidebarCollapsed,
  SIDEBAR_STORAGE_KEY,
  writeSidebarCollapsed,
} from "@/lib/layout/sidebar";

function memoryStorage() {
  const store = new Map<string, string>();
  return {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, value: string) => {
      store.set(key, value);
    },
  };
}

test("sidebar terbuka secara bawaan tanpa penyimpanan", () => {
  assert.equal(readSidebarCollapsed(null), false);
});

test("sidebar membaca keadaan susut dari penyimpanan", () => {
  const storage = memoryStorage();
  storage.setItem(SIDEBAR_STORAGE_KEY, "1");

  assert.equal(readSidebarCollapsed(storage), true);
});

test("sidebar menyimpan keadaan susut", () => {
  const storage = memoryStorage();
  writeSidebarCollapsed(storage, true);

  assert.equal(storage.getItem(SIDEBAR_STORAGE_KEY), "1");
});

test("sidebar menyimpan keadaan terbuka", () => {
  const storage = memoryStorage();
  writeSidebarCollapsed(storage, false);

  assert.equal(storage.getItem(SIDEBAR_STORAGE_KEY), "0");
});

test("inisial melewati gelar dan memakai dua nama terakhir", () => {
  assert.equal(initialsOf("Dr. Rina Kusuma"), "RK");
});

test("inisial memakai huruf pertama bila nama satu kata", () => {
  assert.equal(initialsOf("Sinta"), "SI");
});

test("inisial memakai cadangan bila nama kosong", () => {
  assert.equal(initialsOf(null), "P");
  assert.equal(initialsOf("   "), "P");
});
