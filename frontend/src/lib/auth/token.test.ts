import assert from "node:assert/strict";
import test from "node:test";

import {
  ACCESS_TOKEN_KEY,
  clearAccessToken,
  readAccessToken,
  saveAccessToken,
  type TokenStorage,
} from "@/lib/auth/token";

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

test("token_menyimpan_dan_membaca_telisik_access_token", () => {
  const storage = new MemoryStorage();
  saveAccessToken("token-abc", storage);
  assert.equal(storage.getItem(ACCESS_TOKEN_KEY), "token-abc");
  assert.equal(readAccessToken(storage), "token-abc");
});

test("token_menghapus_saat_logout", () => {
  const storage = new MemoryStorage();
  saveAccessToken("token-abc", storage);
  clearAccessToken(storage);
  assert.equal(readAccessToken(storage), null);
});

test("token_aman_tanpa_penyimpanan_dan_menolak_nilai_kosong", () => {
  assert.equal(readAccessToken(null), null);
  const storage = new MemoryStorage();
  saveAccessToken("   ", storage);
  assert.equal(readAccessToken(storage), null);
  assert.doesNotThrow(() => clearAccessToken(null));
});
