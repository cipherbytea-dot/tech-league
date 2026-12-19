import assert from "node:assert/strict";
import test from "node:test";

import {
  confirmPasswordReset,
  login,
  register,
  requestPasswordReset,
} from "@/lib/api/auth";
import {
  getTokenExpiry,
  isTokenValid,
  readAccessToken,
  type TokenStorage,
} from "@/lib/auth/token";

const API_URL = "http://api.test";
const originalFetch = globalThis.fetch;
const originalUrl = process.env.NEXT_PUBLIC_API_URL;

interface CapturedRequest {
  url: string;
  method: string | undefined;
  body: string | undefined;
}

async function withFetch<T>(
  response: Response,
  run: (captured: CapturedRequest) => Promise<T>,
): Promise<T> {
  process.env.NEXT_PUBLIC_API_URL = API_URL;
  const captured: CapturedRequest = { body: undefined, method: undefined, url: "" };
  globalThis.fetch = async (input, init) => {
    captured.url = String(input);
    captured.method = init?.method;
    captured.body = typeof init?.body === "string" ? init.body : undefined;
    return response;
  };
  try {
    return await run(captured);
  } finally {
    globalThis.fetch = originalFetch;
    process.env.NEXT_PUBLIC_API_URL = originalUrl;
  }
}

test("login_mengirim_kredensial_dan_mengembalikan_token", async () => {
  const payload = {
    access_token: "token-login",
    expires_in: 3600,
    token_type: "bearer",
    user: {
      email: "rina@kampus.ac.id",
      full_name: "Dr. Rina Kusuma",
      id: "user-1",
      institution: "Universitas Contoh",
      role: "pengusul",
    },
  };
  const result = await withFetch(
    new Response(JSON.stringify(payload), {
      headers: { "Content-Type": "application/json" },
      status: 200,
    }),
    async (captured) => {
      const response = await login({
        email: " Rina@Kampus.ac.id ",
        password: "rahasia123",
      });
      assert.equal(captured.url, `${API_URL}/api/v1/auth/login`);
      assert.equal(captured.method, "POST");
      assert.deepEqual(JSON.parse(captured.body ?? "{}"), {
        email: "rina@kampus.ac.id",
        password: "rahasia123",
      });
      return response;
    },
  );
  assert.equal(result.access_token, "token-login");
  assert.equal(result.user.role, "pengusul");
});

test("register_mengirim_data_akun_baru", async () => {
  const payload = {
    access_token: "token-register",
    expires_in: 3600,
    token_type: "bearer",
    user: {
      email: "budi@kampus.ac.id",
      full_name: "Budi Santoso",
      id: "user-2",
      institution: null,
      role: "pengusul",
    },
  };
  await withFetch(
    new Response(JSON.stringify(payload), {
      headers: { "Content-Type": "application/json" },
      status: 201,
    }),
    async (captured) => {
      const response = await register({
        email: "budi@kampus.ac.id",
        full_name: " Budi Santoso ",
        password: "rahasia123",
      });
      assert.equal(captured.url, `${API_URL}/api/v1/auth/register`);
      assert.equal(captured.method, "POST");
      assert.deepEqual(JSON.parse(captured.body ?? "{}"), {
        email: "budi@kampus.ac.id",
        full_name: "Budi Santoso",
        password: "rahasia123",
      });
      assert.equal(response.access_token, "token-register");
    },
  );
});

test("requestPasswordReset_menerima_respons_202_tanpa_enumerasi", async () => {
  const result = await withFetch(
    new Response(JSON.stringify({ status: "accepted" }), {
      headers: { "Content-Type": "application/json" },
      status: 202,
    }),
    async (captured) => {
      const response = await requestPasswordReset({ email: "Rina@Kampus.ac.id" });
      assert.equal(captured.url, `${API_URL}/api/v1/auth/password-reset/request`);
      assert.deepEqual(JSON.parse(captured.body ?? "{}"), {
        email: "rina@kampus.ac.id",
      });
      return response;
    },
  );
  assert.equal(result.status, "accepted");
});

test("confirmPasswordReset_mengirim_token_dan_sandi_baru", async () => {
  await withFetch(new Response(null, { status: 204 }), async (captured) => {
    await confirmPasswordReset({
      new_password: "sandiBaru123",
      token: "token-reset",
    });
    assert.equal(captured.url, `${API_URL}/api/v1/auth/password-reset/confirm`);
    assert.equal(captured.method, "POST");
    assert.deepEqual(JSON.parse(captured.body ?? "{}"), {
      new_password: "sandiBaru123",
      token: "token-reset",
    });
  });
});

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

test("login_menyimpan_token_dan_expiry_satu_jam", async () => {
  const storage = new MemoryStorage();
  const globalWithWindow = globalThis as unknown as { window?: unknown };
  globalWithWindow.window = { localStorage: storage };
  try {
    const payload = {
      access_token: "token-login",
      expires_in: 3600,
      token_type: "bearer",
      user: {
        email: "rina@kampus.ac.id",
        full_name: "Dr. Rina Kusuma",
        id: "user-1",
        institution: "Universitas Contoh",
        role: "pengusul",
      },
    };
    await withFetch(
      new Response(JSON.stringify(payload), {
        headers: { "Content-Type": "application/json" },
        status: 200,
      }),
      async () => {
        await login({
          email: "rina@kampus.ac.id",
          password: "rahasia123",
        });
      },
    );
    const now = Date.now();
    const expiry = getTokenExpiry(storage);
    assert.equal(readAccessToken(storage), "token-login");
    assert.equal(isTokenValid(storage), true);
    assert.ok(expiry !== null && expiry > now + 3_500_000);
    assert.ok(expiry !== null && expiry <= now + 3_600_000 + 1_000);
  } finally {
    delete globalWithWindow.window;
  }
});
