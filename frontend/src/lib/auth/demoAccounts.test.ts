import assert from "node:assert/strict";
import test from "node:test";

import {
  listLoginAccounts,
  readDemoAccounts,
  readRegisteredAccounts,
  REGISTERED_ACCOUNTS_KEY,
  removeRegisteredAccount,
  saveRegisteredAccount,
} from "@/lib/auth/demoAccounts";
import type { TokenStorage } from "@/lib/auth/token";

class MemoryStorage implements TokenStorage {
  private readonly items = new Map<string, string>();

  getItem(key: string): string | null {
    return this.items.get(key) ?? null;
  }

  setItem(key: string, value: string): void {
    this.items.set(key, value);
  }

  removeItem(key: string): void {
    this.items.delete(key);
  }
}

const originalDemoAccounts = process.env.NEXT_PUBLIC_DEMO_ACCOUNTS;

function withDemoAccounts(raw: string | undefined) {
  if (raw === undefined) {
    delete process.env.NEXT_PUBLIC_DEMO_ACCOUNTS;
    return;
  }
  process.env.NEXT_PUBLIC_DEMO_ACCOUNTS = raw;
}

function readRaw(storage: TokenStorage): string {
  return storage.getItem(REGISTERED_ACCOUNTS_KEY) ?? "";
}

test("readDemoAccounts_membaca_json_lingkungan", () => {
  withDemoAccounts(
    JSON.stringify([
      { email: "Dosen@Kampus.ac.id", password: "rahasia123", label: "Dosen" },
    ]),
  );
  try {
    const accounts = readDemoAccounts();
    assert.equal(accounts.length, 1);
    assert.equal(accounts[0]?.email, "dosen@kampus.ac.id");
    assert.equal(accounts[0]?.password, "rahasia123");
  } finally {
    withDemoAccounts(originalDemoAccounts);
  }
});

test("readDemoAccounts_mengabaikan_json_rusak_atau_bukan_larik", () => {
  withDemoAccounts("{bukan json");
  assert.deepEqual(readDemoAccounts(), []);
  withDemoAccounts(JSON.stringify({ email: "a@b.c" }));
  assert.deepEqual(readDemoAccounts(), []);
  withDemoAccounts(undefined);
  assert.deepEqual(readDemoAccounts(), []);
});

test("saveRegisteredAccount_menyimpan_dan_menimpa_email_sama", () => {
  const storage = new MemoryStorage();
  saveRegisteredAccount({ email: "Rina@Kampus.ac.id", label: "Rina" }, storage);
  saveRegisteredAccount(
    { email: "rina@kampus.ac.id", label: "Rina Baru" },
    storage,
  );

  const accounts = readRegisteredAccounts(storage);
  assert.equal(accounts.length, 1);
  assert.equal(accounts[0]?.email, "rina@kampus.ac.id");
  assert.equal(accounts[0]?.label, "Rina Baru");
});

test("saveRegisteredAccount_tidak_menyimpan_kata_sandi", () => {
  const storage = new MemoryStorage();
  saveRegisteredAccount({ email: "rina@kampus.ac.id", label: "Rina" }, storage);

  const raw = readRaw(storage);
  assert.ok(raw.length > 0);
  assert.equal(raw.includes("password"), false);
  assert.equal(raw.includes("satu12345"), false);
});

test("readRegisteredAccounts_membuang_kata_sandi_data_lama", () => {
  const storage = new MemoryStorage();
  storage.setItem(
    REGISTERED_ACCOUNTS_KEY,
    JSON.stringify([
      { email: "rina@kampus.ac.id", password: "satu12345", label: "Rina" },
    ]),
  );

  const accounts = readRegisteredAccounts(storage);
  assert.equal(accounts.length, 1);
  assert.equal(accounts[0]?.email, "rina@kampus.ac.id");
  assert.equal(accounts[0]?.label, "Rina");
  assert.equal(readRaw(storage).includes("password"), false);
  assert.equal(readRaw(storage).includes("satu12345"), false);
});

test("readRegisteredAccounts_mengembalikan_kosong_untuk_data_rusak", () => {
  const storage = new MemoryStorage();
  storage.setItem(REGISTERED_ACCOUNTS_KEY, "{rusak");
  assert.deepEqual(readRegisteredAccounts(storage), []);
});

test("listLoginAccounts_mendahulukan_terdaftar_dan_menyaring_demo_ganda", () => {
  const storage = new MemoryStorage();
  saveRegisteredAccount(
    { email: "peneliti@telisik.example", label: "Peneliti" },
    storage,
  );
  withDemoAccounts(
    JSON.stringify([
      { email: "peneliti@telisik.example", password: "demo12345", label: "Demo" },
      { email: "lain@kampus.ac.id", password: "demo12345", label: "Lain" },
    ]),
  );
  try {
    const { demo, registered } = listLoginAccounts(storage);
    assert.equal(registered.length, 1);
    assert.equal(registered[0]?.password, undefined);
    assert.equal(demo.length, 1);
    assert.equal(demo[0]?.email, "lain@kampus.ac.id");
  } finally {
    withDemoAccounts(originalDemoAccounts);
  }
});

test("removeRegisteredAccount_menghapus_akun_terdaftar_dari_storage", () => {
  const storage = new MemoryStorage();
  saveRegisteredAccount({ email: "Rina@Kampus.ac.id", label: "Rina" }, storage);
  saveRegisteredAccount({ email: "lain@kampus.ac.id", label: "Lain" }, storage);

  removeRegisteredAccount("rina@kampus.ac.id", storage);

  const accounts = readRegisteredAccounts(storage);
  assert.equal(accounts.length, 1);
  assert.equal(accounts[0]?.email, "lain@kampus.ac.id");
});

test("removeRegisteredAccount_email_tidak_ditemukan_tidak_menimbulkan_galat", () => {
  const storage = new MemoryStorage();
  saveRegisteredAccount({ email: "Rina@Kampus.ac.id", label: "Rina" }, storage);

  removeRegisteredAccount("tidak@ada.ac.id", storage);

  const accounts = readRegisteredAccounts(storage);
  assert.equal(accounts.length, 1);
  assert.equal(accounts[0]?.email, "rina@kampus.ac.id");
});
