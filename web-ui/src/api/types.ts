export type SearchMethod = "basic" | "local" | "global" | "drift";

export interface DatasetSummary {
  key: string;
  name: string;
  description: string;
  community_level: number;
}

export type ContextRecords = Record<string, Record<string, unknown>[]>;

export interface SearchResult {
  method: string;
  response: string;
  context: ContextRecords;
  error?: string | null;
}

export interface SearchRequest {
  query: string;
  dataset: string;
  methods: SearchMethod[];
  community_level?: number | null;
  // Prior conversation turns (role: "user"|"assistant"). local/basic use these
  // for multi-turn (query is rewritten to standalone, then retrieved).
  history?: { role: string; content: string }[];
}

export interface QuestionsRequest {
  dataset: string;
  n: number;
}

export interface QuestionsOut {
  questions: string[];
}

// SSE event shapes (server -> client)
export interface SSEDelta {
  method: SearchMethod;
  event: "delta";
  delta: string;
}
export interface SSEContext {
  method: SearchMethod;
  event: "context";
  context: ContextRecords;
}
export interface SSEDone {
  event: "done";
}
export interface SSEError {
  method?: string;
  event: "error";
  message: string;
}
export type SSEEvent = SSEDelta | SSEContext | SSEDone | SSEError;
