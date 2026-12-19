import assert from "node:assert/strict";
import test from "node:test";

import { apiFetch, ApiError } from "@/lib/api/client";
import {
  createShareLink,
  getSharedProject,
  listShareLinks,
  revokeShareLink,
} from "./share";

const API_URL = "http://api.test";
const originalFetch = globalThis.fetch;
const originalUrl = process.env.NEXT_PUBLIC_API_URL;

interface MockFetchInit extends RequestInit {
  url?: string;
}

function mockFetch(response: Response, check: (init: MockFetchInit | undefined) => void) {
  globalThis.fetch = async (input, init) => {
    const url = typeof input === "string" ? input : (input as Request).url;
    check({ ...init, url });
    return response;
  };
}

function setup() {
  process.env.NEXT_PUBLIC_API_URL = API_URL;
}

function teardown() {
  globalThis.fetch = originalFetch;
  process.env.NEXT_PUBLIC_API_URL = originalUrl;
}

test("createShareLink_mengirim_request_dengan_idempotency_key", async () => {
  const payload = {
    id: "share-1",
    token: "secret-token",
    url: "https://app.example/share/secret-token",
    expires_at: "2026-12-26T16:59:00Z",
  };
  setup();
  try {
    let capturedInit: MockFetchInit | undefined;
    mockFetch(
      new Response(JSON.stringify(payload), {
        headers: { "Content-Type": "application/json" },
        status: 201,
      }),
      (init) => {
        capturedInit = init;
      },
    );
    const result = await createShareLink("project-1", { expires_in_days: 7 }, "idem-key-1");
    assert.equal(capturedInit?.method, "POST");
    const headers = new Headers(capturedInit?.headers);
    assert.equal(headers.get("Idempotency-Key"), "idem-key-1");
    assert.deepEqual(JSON.parse(capturedInit?.body as string ?? "{}"), { expires_in_days: 7 });
    assert.deepEqual(result, payload);
  } finally {
    teardown();
  }
});

test("listShareLinks_mengambil_daftar_tautan", async () => {
  const payload = {
    items: [
      { id: "share-1", expires_at: "2026-12-26T16:59:00Z", revoked_at: null, created_at: "2026-12-19T16:59:00Z" },
    ],
    total: 1,
    limit: 20,
    offset: 0,
  };
  setup();
  try {
    let capturedUrl = "";
    mockFetch(
      new Response(JSON.stringify(payload), {
        headers: { "Content-Type": "application/json" },
        status: 200,
      }),
      (init) => {
        capturedUrl = String(init?.url ?? "");
      },
    );
    const result = await listShareLinks("project-1", { limit: 20 });
    assert.match(capturedUrl, /\/projects\/project-1\/share-links\?limit=20/);
    assert.deepEqual(result, payload);
  } finally {
    teardown();
  }
});

test("revokeShareLink_mengirim_delete", async () => {
  setup();
  try {
    let capturedMethod = "";
    let capturedUrl = "";
    mockFetch(
      new Response(null, { status: 204 }),
      (init) => {
        capturedMethod = init?.method ?? "";
        capturedUrl = String(init?.url ?? "");
      },
    );
    await revokeShareLink("share-1");
    assert.equal(capturedMethod, "DELETE");
    assert.match(capturedUrl, /\/share-links\/share-1/);
  } finally {
    teardown();
  }
});

test("getSharedProject_mengambil_payload_publik_tanpa_auth", async () => {
  const payload = {
    project: { title: "Proposal A", scheme_name: "PDP 2026", deadline_label: "25 Des 2026, 23.59 WIB" },
    readiness: { penggugur_open: 2, catatan_open: 3, readiness_score: 20 },
    findings: [
      { code: "MARGIN_KIRI", title: "Margin kiri", severity: "penggugur", confidence: "pasti", evidence: { guide_page: 1, draft_page: 2 }, status: "open" },
    ],
    references: [
      { title: "Artikel X", authors: "A, B", year: 2021, status: "verified", verified_via: "crossref" },
    ],
    disclaimer: "Hasil ini alat bantu...",
  };
  setup();
  try {
    let capturedUrl = "";
    let capturedAuth: string | null = null;
    mockFetch(
      new Response(JSON.stringify(payload), {
        headers: { "Content-Type": "application/json" },
        status: 200,
      }),
      (init) => {
        capturedUrl = String(init?.url ?? "");
        capturedAuth = new Headers(init?.headers).get("Authorization");
      },
    );
    const result = await getSharedProject("token-abc");
    assert.match(capturedUrl, /\/share\/token-abc/);
    // skipAuth should omit Authorization header
    assert.equal(capturedAuth, null);
    assert.deepEqual(result, payload);
  } finally {
    teardown();
  }
});
