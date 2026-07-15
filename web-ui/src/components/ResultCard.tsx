import { Alert, Card, Spin } from "antd";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";
import { formatResponseHyperlinks } from "../lib/format";
import { CitationPanel } from "./CitationPanel";
import type { ResultEntry } from "../stores/useAppStore";
import type { SearchMethod } from "../api/types";

const TITLES: Record<string, string> = {
  local: "Local · 本地图谱检索",
  global: "Global · 全局社区检索",
  drift: "Drift · 漂移检索",
  basic: "Basic · 基础 RAG",
};

export function ResultCard({
  method,
  entry,
  streaming,
}: {
  method: SearchMethod;
  entry: ResultEntry | undefined;
  streaming: boolean;
}) {
  const body = entry?.response ?? "";
  const html = body ? formatResponseHyperlinks(body, method) : "";
  const hasContext = entry?.context && Object.keys(entry.context).length > 0;

  return (
    <Card title={TITLES[method] ?? method} size="small" style={{ height: "100%" }}>
      {entry?.error ? (
        <Alert type="error" message={entry.error} showIcon />
      ) : body ? (
        <div className="answer-body">
          <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>
            {html}
          </ReactMarkdown>
          {streaming && <span className="cursor">▍</span>}
        </div>
      ) : (
        <div style={{ padding: 24, textAlign: "center" }}>
          <Spin />
        </div>
      )}
      {hasContext && <CitationPanel method={method} context={entry!.context} />}
    </Card>
  );
}
