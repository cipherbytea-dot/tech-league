import assert from "node:assert/strict";
import test from "node:test";

import { SseParser, parseRunEvent } from "@/lib/tracking/sse";

const VALID_EVENT = {
  created_at: "2026-12-12T08:30:00Z",
  message: "Mengukur format DOCX",
  payload: { confidence: "pasti" },
  seq: 42,
  tool_name: "measure_format",
  type: "tool_call",
};

function frame(data: unknown, id = "42"): string {
  return `id: ${id}\nevent: run_event\ndata: ${JSON.stringify(data)}\n\n`;
}

test("parser menggabungkan potongan chunk yang terbelah", () => {
  const parser = new SseParser();
  const raw = frame(VALID_EVENT);

  assert.deepEqual(parser.feed(raw.slice(0, 30)), []);
  const frames = parser.feed(raw.slice(30));

  assert.equal(frames.length, 1);
  assert.equal(frames[0]?.id, "42");
  assert.equal(frames[0]?.event, "run_event");
});

test("parser menangani dua frame dalam satu chunk dan CRLF", () => {
  const parser = new SseParser();
  const raw =
    "id: 1\r\nevent: run_event\r\ndata: {\"seq\":1}\r\n\r\n" +
    "id: 2\r\nevent: run_event\r\ndata: {\"seq\":2}\r\n\r\n";
  const frames = parser.feed(raw);

  assert.equal(frames.length, 2);
  assert.equal(frames[0]?.data, '{"seq":1}');
  assert.equal(frames[1]?.data, '{"seq":2}');
});

test("parser mengabaikan komentar heartbeat", () => {
  const parser = new SseParser();
  const frames = parser.feed(": ping\n\n");

  assert.deepEqual(frames, []);
});

test("flush mengembalikan frame tanpa baris kosong penutup", () => {
  const parser = new SseParser();
  parser.feed('event: run_event\ndata: {"seq":7}');
  const frames = parser.flush();

  assert.equal(frames.length, 1);
  assert.equal(frames[0]?.data, '{"seq":7}');
});

test("parseRunEvent menerima event yang sesuai kontrak", () => {
  const event = parseRunEvent({
    data: JSON.stringify(VALID_EVENT),
    event: "run_event",
    id: "42",
  });

  assert.ok(event);
  assert.equal(event.seq, 42);
  assert.equal(event.type, "tool_call");
  assert.equal(event.tool_name, "measure_format");
  assert.deepEqual(event.payload, { confidence: "pasti" });
});

test("parseRunEvent menolak tipe event di luar enum", () => {
  const event = parseRunEvent({
    data: JSON.stringify({ ...VALID_EVENT, type: "heartbeat" }),
    event: "run_event",
    id: null,
  });

  assert.equal(event, null);
});

test("parseRunEvent menolak seq yang bukan bilangan bulat positif", () => {
  for (const seq of [0, -1, 1.5, "42"]) {
    const event = parseRunEvent({
      data: JSON.stringify({ ...VALID_EVENT, seq }),
      event: "run_event",
      id: null,
    });
    assert.equal(event, null, `seq ${String(seq)} seharusnya ditolak`);
  }
});

test("parseRunEvent menolak data rusak dan event bernama lain", () => {
  assert.equal(
    parseRunEvent({ data: "{rusak", event: "run_event", id: null }),
    null,
  );
  assert.equal(
    parseRunEvent({
      data: JSON.stringify(VALID_EVENT),
      event: "ping",
      id: null,
    }),
    null,
  );
});

test("parseRunEvent mengosongkan payload yang bukan objek", () => {
  const event = parseRunEvent({
    data: JSON.stringify({ ...VALID_EVENT, payload: [1, 2] }),
    event: "run_event",
    id: null,
  });

  assert.ok(event);
  assert.deepEqual(event.payload, {});
});
