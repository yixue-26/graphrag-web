import { create } from "zustand";
import type { ContextRecords, DatasetSummary, SearchMethod } from "../api/types";
import { runSearch } from "../api/datasets";
import { runSearchStream } from "../api/search";

export interface ResultEntry {
  response: string;
  context: ContextRecords;
  error?: string | null;
}

/** One conversational turn: the user's question + per-method answers. */
export interface Turn {
  id: string;
  query: string;
  results: Partial<Record<SearchMethod, ResultEntry>>;
}

interface ChatTurn {
  role: string;
  content: string;
}

interface AppState {
  datasets: DatasetSummary[];
  selectedDataset: string | null;
  methods: SearchMethod[];
  communityLevel: number | null;
  question: string;
  generatedQuestions: string[];

  turns: Turn[];
  loading: boolean;
  streaming: boolean;
  globalError: string | null;

  // actions
  setDatasets: (ds: DatasetSummary[]) => void;
  setDataset: (key: string) => void;
  toggleMethod: (m: SearchMethod) => void;
  setCommunityLevel: (n: number | null) => void;
  setQuestion: (q: string) => void;
  setGeneratedQuestions: (qs: string[]) => void;

  clearConversation: () => void;
  initMethod: (turnId: string, m: SearchMethod) => void;
  appendDelta: (turnId: string, m: SearchMethod, chunk: string) => void;
  finalizeMethod: (turnId: string, m: SearchMethod, context: ContextRecords) => void;
  setMethodResult: (turnId: string, m: SearchMethod, entry: ResultEntry) => void;
  setMethodError: (turnId: string, m: SearchMethod, msg: string) => void;

  runSearch: (stream: boolean) => Promise<void>;
}

const DEFAULT_METHODS: SearchMethod[] = ["local", "global"];
let _turnSeq = 0;
const nextTurnId = () => `t${++_turnSeq}`;

export const useAppStore = create<AppState>((set, get) => ({
  datasets: [],
  selectedDataset: null,
  methods: DEFAULT_METHODS,
  communityLevel: null,
  question: "",
  generatedQuestions: [],
  turns: [],
  loading: false,
  streaming: false,
  globalError: null,

  setDatasets: (ds) => set({ datasets: ds }),
  setDataset: (key) => set({ selectedDataset: key, turns: [], generatedQuestions: [], globalError: null }),
  toggleMethod: (m) =>
    set((s) => {
      const has = s.methods.includes(m);
      const next = has ? s.methods.filter((x) => x !== m) : [...s.methods, m];
      return { methods: next.length ? next : s.methods };
    }),
  setCommunityLevel: (n) => set({ communityLevel: n }),
  setQuestion: (q) => set({ question: q }),
  setGeneratedQuestions: (qs) => set({ generatedQuestions: qs }),

  clearConversation: () => set({ turns: [], globalError: null }),

  initMethod: (turnId, m) =>
    set((s) => ({
      turns: s.turns.map((t) =>
        t.id === turnId ? { ...t, results: { ...t.results, [m]: { response: "", context: {}, error: null } } } : t
      ),
    })),
  appendDelta: (turnId, m, chunk) =>
    set((s) => ({
      turns: s.turns.map((t) => {
        if (t.id !== turnId) return t;
        const prev = t.results[m] ?? { response: "", context: {} };
        return { ...t, results: { ...t.results, [m]: { ...prev, response: prev.response + chunk } } };
      }),
    })),
  finalizeMethod: (turnId, m, context) =>
    set((s) => ({
      turns: s.turns.map((t) => {
        if (t.id !== turnId) return t;
        const prev = t.results[m] ?? { response: "", context: {} };
        return { ...t, results: { ...t.results, [m]: { ...prev, context } } };
      }),
    })),
  setMethodResult: (turnId, m, entry) =>
    set((s) => ({
      turns: s.turns.map((t) => (t.id === turnId ? { ...t, results: { ...t.results, [m]: entry } } : t)),
    })),
  setMethodError: (turnId, m, msg) =>
    set((s) => ({
      turns: s.turns.map((t) => {
        if (t.id !== turnId) return t;
        const prev = t.results[m] ?? { response: "", context: {} };
        return { ...t, results: { ...t.results, [m]: { ...prev, error: msg } } };
      }),
    })),

  runSearch: async (stream) => {
    const { selectedDataset, question, methods, communityLevel } = get();
    if (!selectedDataset || !question.trim() || methods.length === 0) return;

    const query = question.trim();
    // Build history from PRIOR turns (before appending the new one).
    const primary = (t: Turn) =>
      t.results.local?.response || t.results[methods[0] as SearchMethod]?.response || "";
    const history: ChatTurn[] = [];
    for (const t of get().turns) {
      history.push({ role: "user", content: t.query });
      const ans = primary(t);
      if (ans) history.push({ role: "assistant", content: ans });
    }

    const turn: Turn = { id: nextTurnId(), query, results: {} };
    set((s) => ({
      turns: [...s.turns, turn],
      globalError: null,
      question: "",
      streaming: stream,
      loading: !stream,
    }));

    const req = { query, dataset: selectedDataset, methods, community_level: communityLevel, history };

    try {
      if (stream) {
        for (const m of methods) get().initMethod(turn.id, m);
        for await (const ev of runSearchStream(req)) {
          if (ev.event === "delta") {
            get().appendDelta(turn.id, ev.method, ev.delta);
          } else if (ev.event === "context") {
            get().finalizeMethod(turn.id, ev.method, ev.context);
          } else if (ev.event === "error") {
            const m = (ev.method as SearchMethod) ?? methods[0];
            get().setMethodError(turn.id, m, ev.message);
          }
        }
      } else {
        const out = await runSearch(req);
        for (const r of out) {
          get().setMethodResult(turn.id, r.method as SearchMethod, {
            response: r.response,
            context: r.context,
            error: r.error ?? null,
          });
        }
      }
    } catch (e) {
      set({ globalError: e instanceof Error ? e.message : String(e) });
    } finally {
      set({ loading: false, streaming: false });
    }
  },
}));
