import { API_BASE } from "./client";
import type { SSEEvent, SearchRequest } from "./types";

/**
 * Stream search results as SSE. The server sends frames delimited by blank
 * lines, each with a `data: <json>` line. We parse incrementally so the UI
 * can render tokens as they arrive.
 */
export async function* runSearchStream(req: SearchRequest): AsyncGenerator<SSEEvent> {
  const res = await fetch(`${API_BASE}/search/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!res.ok || !res.body) {
    throw new Error(`stream failed: ${res.status} ${await res.text().catch(() => "")}`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    // SSE frames are separated by a blank line, which sse-starlette emits as
    // CRLF ("\r\n\r\n"). Normalize to LF so a single "\n\n" split works.
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");

    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) >= 0) {
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      const dataLine = frame.split("\n").find((l) => l.startsWith("data:"));
      if (!dataLine) continue;
      const json = dataLine.slice(5).trim();
      if (!json) continue;
      try {
        yield JSON.parse(json) as SSEEvent;
      } catch {
        // ignore malformed partial frames
      }
    }
  }
}
