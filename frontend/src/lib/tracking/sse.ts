import {
  ApiError,
  applyRefreshedToken,
  getApiBaseUrl,
  getAuthorizationHeaders,
  handleSessionExpired,
} from "@/lib/api/client";
import type { RunEvent, RunEventType } from "@/lib/api/types";

export interface SseFrame {
  id: string | null;
  event: string | null;
  data: string;
}

const RUN_EVENT_TYPES: readonly RunEventType[] = [
  "plan",
  "tool_call",
  "tool_result",
  "finding",
  "gate",
  "status",
  "error",
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isRunEventType(value: string): value is RunEventType {
  return (RUN_EVENT_TYPES as readonly string[]).includes(value);
}

function parseFrame(raw: string): SseFrame | null {
  let id: string | null = null;
  let event: string | null = null;
  const dataLines: string[] = [];

  for (const line of raw.split(/\r?\n/)) {
    if (line === "" || line.startsWith(":")) {
      continue;
    }

    const separator = line.indexOf(":");
    const field = separator === -1 ? line : line.slice(0, separator);
    let value = separator === -1 ? "" : line.slice(separator + 1);
    if (value.startsWith(" ")) {
      value = value.slice(1);
    }

    if (field === "id") {
      id = value;
    } else if (field === "event") {
      event = value;
    } else if (field === "data") {
      dataLines.push(value);
    }
  }

  if (dataLines.length === 0) {
    return null;
  }

  return { id, event, data: dataLines.join("\n") };
}

export class SseParser {
  private buffer = "";

  feed(chunk: string): SseFrame[] {
    this.buffer += chunk;
    const frames: SseFrame[] = [];

    let boundary = /\r?\n\r?\n/.exec(this.buffer);
    while (boundary) {
      const raw = this.buffer.slice(0, boundary.index);
      this.buffer = this.buffer.slice(boundary.index + boundary[0].length);
      const frame = parseFrame(raw);
      if (frame) {
        frames.push(frame);
      }
      boundary = /\r?\n\r?\n/.exec(this.buffer);
    }

    return frames;
  }

  flush(): SseFrame[] {
    if (this.buffer.trim() === "") {
      this.buffer = "";
      return [];
    }

    const frame = parseFrame(this.buffer);
    this.buffer = "";
    return frame ? [frame] : [];
  }
}

export function parseRunEvent(frame: SseFrame): RunEvent | null {
  if (frame.event && frame.event !== "run_event") {
    return null;
  }

  let body: unknown;
  try {
    body = JSON.parse(frame.data);
  } catch {
    return null;
  }

  if (!isRecord(body)) {
    return null;
  }

  const { seq, type, tool_name, message, payload, created_at } = body;
  if (
    typeof seq !== "number" ||
    !Number.isInteger(seq) ||
    seq <= 0 ||
    typeof type !== "string" ||
    !isRunEventType(type)
  ) {
    return null;
  }

  return {
    seq,
    type,
    tool_name: typeof tool_name === "string" ? tool_name : null,
    message: typeof message === "string" ? message : null,
    payload: isRecord(payload) ? payload : {},
    created_at: typeof created_at === "string" ? created_at : "",
  };
}

export async function* readRunEventStream(
  runId: string,
  afterSeq: number,
  signal: AbortSignal,
): AsyncGenerator<RunEvent> {
  const baseUrl = getApiBaseUrl();
  if (!baseUrl) {
    throw new ApiError(
      0,
      "API_NOT_CONFIGURED",
      "NEXT_PUBLIC_API_URL belum diisi. Panel pelacakan membutuhkan alamat backend.",
    );
  }

  const query = new URLSearchParams({
    after_seq: String(afterSeq),
    stream: "1",
  });
  const response = await fetch(
    `${baseUrl}/api/v1/runs/${runId}/events?${query}`,
    {
      cache: "no-store",
      headers: {
        Accept: "text/event-stream",
        ...getAuthorizationHeaders(),
      },
      signal,
    },
  );

  if (!response.ok) {
    if (response.status === 401) {
      handleSessionExpired();
    }
    throw new ApiError(
      response.status,
      "STREAM_FAILED",
      "Koneksi pelacakan tidak dapat dibuka.",
    );
  }
  applyRefreshedToken(response);

  if (!response.body) {
    throw new ApiError(
      502,
      "STREAM_UNAVAILABLE",
      "Server tidak mengirim aliran peristiwa.",
    );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  const parser = new SseParser();

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) {
        break;
      }

      const text = decoder.decode(value, { stream: true });
      for (const frame of parser.feed(text)) {
        const event = parseRunEvent(frame);
        if (event) {
          yield event;
        }
      }
    }

    for (const frame of parser.flush()) {
      const event = parseRunEvent(frame);
      if (event) {
        yield event;
      }
    }
  } finally {
    reader.releaseLock();
  }
}
