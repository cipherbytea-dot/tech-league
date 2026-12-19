import assert from "node:assert/strict";
import test from "node:test";

import {
  ACCESS_TOKEN_KEY,
  clearAccessToken,
  getTokenExpiry,
  isTokenValid,
  readAccessToken,
  saveAccessToken,
  TOKEN_EXPIRY_KEY,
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

function withFrozenNow<T>(now: number, run: () => T): T {
  const originalNow = Date.now;
  Date.now = () => now;
  try {
    return run();
  } finally {
    Date.now = originalNow;
  }
}

test("token_menyimpan_token_dan_waktu_kedaluwarsa", () => {
  const storage = new MemoryStorage();
  withFrozenNow(1_000_000, () => {
    saveAccessToken("token-abc", 3600, storage);
    assert.equal(storage.getItem(ACCESS_TOKEN_KEY), "token-abc");
    assert.equal(storage.getItem(TOKEN_EXPIRY_KEY), "4600000");
    assert.equal(readAccessToken(storage), "token-abc");
    assert.equal(getTokenExpiry(storage), 4_600_000);
    assert.equal(isTokenValid(storage), true);
  });
});

test("token_kedaluwarsa_setelah_satu_jam_tanpa_aktivitas", () => {
  const storage = new MemoryStorage();
  withFrozenNow(1_000_000, () => {
    saveAccessToken("token-abc", 3600, storage);
    assert.equal(isTokenValid(storage), true);
  });
  withFrozenNow(1_000_000 + 3_600_000, () => {
    assert.equal(isTokenValid(storage), false);
  });
});

test("token_menghapus_token_dan_expiry_saat_logout", () => {
  const storage = new MemoryStorage();
  withFrozenNow(1_000_000, () => {
    saveAccessToken("token-abc", 3600, storage);
    clearAccessToken(storage);
    assert.equal(readAccessToken(storage), null);
    assert.equal(getTokenExpiry(storage), null);
    assert.equal(isTokenValid(storage), false);
  });
});

test("token_tanpa_expiry_atau_kosong_tidak_valid", () => {
  assert.equal(isTokenValid(null), false);
  const storage = new MemoryStorage();
  storage.setItem(ACCESS_TOKEN_KEY, "token-lama");
  assert.equal(isTokenValid(storage), false);
  saveAccessToken("   ", 3600, storage);
  assert.equal(readAccessToken(storage), null);
  assert.equal(isTokenValid(storage), false);
  assert.doesNotThrow(() => clearAccessToken(null));
});
