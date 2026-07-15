import { apiGet, apiPost } from "./client";
import type { DatasetSummary, QuestionsOut, QuestionsRequest, SearchRequest, SearchResult } from "./types";

export function listDatasets(): Promise<DatasetSummary[]> {
  return apiGet<DatasetSummary[]>("/datasets");
}

export function runSearch(req: SearchRequest): Promise<SearchResult[]> {
  return apiPost<SearchResult[]>("/search", req);
}

export function generateQuestions(req: QuestionsRequest): Promise<QuestionsOut> {
  return apiPost<QuestionsOut>("/questions", req);
}
