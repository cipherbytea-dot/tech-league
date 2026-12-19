import assert from "node:assert/strict";
import test from "node:test";

import {
  ApiError,
  apiFetch,
  applyRefreshedToken,
  handleSessionExpired,
} from "@/lib/api/client";
import {
  ACCESS_TOKEN_KEY,
  isTokenValid,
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

interface StubWindow {
  localStorage: MemoryStorage;
  location: {
    pathname: string;
    search: string;
    assign(url: string): void;
  };
}

const globalWithWindow = globalThis as unknown as { window?: StubWindow };
const API_URL = "http://api.test";
const originalFetch = globalThis.fetch;
const originalUrl = process.env.NEXT_PUBLIC_API_URL;

function installWindow(
  pathname = "/",
  search = "",
): { window: StubWindow; assigned: string[] } {
  const assigned: string[] = [];
  const stub: StubWindow = {
    localStorage: new MemoryStorage(),
    location: {
      pathname,
      search,
      assign(url: string) {
        assigned.push(url);
      },
    },
  };
  globalWithWindow.window = stub;
  return { window: stub, assigned };
}

function restoreWindow(): void {
  delete globalWithWindow.window;
  globalThis.fetch = originalFetch;
  process.env.NEXT_PUBLIC_API_URL = originalUrl;
}

test("applyRefreshedToken_menyimpan_token_baru_dan_kedaluwarsa", () => {
  const { window } = installWindow();
  try {
    const response = new Response(null, {
      headers: { "X-Refreshed-Token": "token-segar" },
      status: 200,
    });
    applyRefreshedToken(response);
    assert.equal(readAccessToken(window.localStorage), "token-segar");
    assert.equal(isTokenValid(window.localStorage), true);
  } finally {
    restoreWindow();
  }
});

test("apiFetch_mengirim_bearer_dan_menyimpan_token_segar", async () => {
  const { window } = installWindow();
  try {
    process.env.NEXT_PUBLIC_API_URL = API_URL;
    saveAccessToken("token-lama", 3600, window.localStorage);
    let sentAuthorization: string | null = null;
    globalThis.fetch = async (_input, init) => {
      sentAuthorization = new Headers(init?.headers).get("Authorization");
      return new Response(JSON.stringify({ user: { id: "user-1" } }), {
        headers: {
          "Content-Type": "application/json",
          "X-Refreshed-Token": "token-baru",
        },
        status: 200,
      });
    };

    await apiFetch("/auth/me");

    assert.equal(sentAuthorization, "Bearer token-lama");
    assert.equal(readAccessToken(window.localStorage), "token-baru");
    assert.equal(isTokenValid(window.localStorage), true);
  } finally {
    restoreWindow();
  }
});

test("apiFetch_401_UNAUTHENTICATED_menghapus_token_dan_ke_login", async () => {
  const { window, assigned } = installWindow("/projects/new", "?tab=1");
  try {
    process.env.NEXT_PUBLIC_API_URL = API_URL;
    saveAccessToken("token-kedaluwarsa", 3600, window.localStorage);
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          error: {
            code: "UNAUTHENTICATED",
            message: "Token akses kedaluwarsa.",
          },
        }),
        { headers: { "Content-Type": "application/json" }, status: 401 },
      );

    await assert.rejects(
      () => apiFetch("/projects"),
      (error: unknown) =>
        error instanceof ApiError && error.code === "UNAUTHENTICATED",
    );

    assert.equal(window.localStorage.getItem(ACCESS_TOKEN_KEY), null);
    assert.deepEqual(assigned, ["/login?next=%2Fprojects%2Fnew%3Ftab%3D1"]);
  } finally {
    restoreWindow();
  }
});

test("handleSessionExpired_tidak_mengalihkan_di_halaman_autentikasi", () => {
  const { window, assigned } = installWindow("/login", "");
  try {
    saveAccessToken("token-kedaluwarsa", 3600, window.localStorage);
    handleSessionExpired();
    assert.equal(readAccessToken(window.localStorage), null);
    assert.deepEqual(assigned, []);
  } finally {
    restoreWindow();
  }
});
