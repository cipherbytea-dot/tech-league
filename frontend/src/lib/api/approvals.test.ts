import assert from "node:assert/strict";
import test from "node:test";

import { retrySendPackage } from "@/lib/api/approvals";

const API_URL = "http://api.test";
const originalFetch = globalThis.fetch;
const originalUrl = process.env.NEXT_PUBLIC_API_URL;

interface CapturedRequest {
  url: string;
  method: string | undefined;
  idempotencyKey: string | null;
  body: string | undefined;
}

async function withFetch<T>(
  response: Response,
  run: (captured: CapturedRequest) => Promise<T>,
): Promise<T> {
  process.env.NEXT_PUBLIC_API_URL = API_URL;
  const captured: CapturedRequest = {
    body: undefined,
    idempotencyKey: null,
    method: undefined,
    url: "",
  };
  globalThis.fetch = async (input, init) => {
    captured.url = String(input);
    captured.method = init?.method;
    captured.idempotencyKey = new Headers(init?.headers).get("Idempotency-Key");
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

test("retrySendPackage_mengirim_post_dengan_kunci_idempotensi", async () => {
  const payload = { run_id: "run-1", status: "completed" as const };
  const result = await withFetch(
    new Response(JSON.stringify(payload), {
      headers: { "Content-Type": "application/json" },
      status: 202,
    }),
    async (captured) => {
      const response = await retrySendPackage("run-1", "kunci-kirim-ulang");
      assert.equal(captured.url, `${API_URL}/api/v1/runs/run-1/send`);
      assert.equal(captured.method, "POST");
      assert.equal(captured.idempotencyKey, "kunci-kirim-ulang");
      assert.equal(captured.body, undefined);
      return response;
    },
  );
  assert.deepEqual(result, payload);
});
