import { Divider, Typography } from "antd";
import { CitationTable } from "./CitationTable";
import type { ContextRecords, SearchMethod } from "../api/types";

const LABELS: Record<string, string> = {
  sources: "源文档片段",
  reports: "AI 生成的社区报告",
};
const ORDER = ["reports", "entities", "relationships", "claims", "sources"];

export function CitationPanel({
  method,
  context,
}: {
  method: SearchMethod;
  context: ContextRecords;
}) {
  const keys = ORDER.filter((k) => (context[k]?.length ?? 0) > 0);
  if (keys.length === 0) return null;

  return (
    <>
      <Divider style={{ margin: "12px 0" }} />
      <Typography.Text strong>引用来源</Typography.Text>
      {keys.map((k) => {
        const label = LABELS[k] ?? `AI 抽取的 ${k}`;
        return (
          <div key={k} style={{ marginTop: 12 }}>
            <Typography.Text type="secondary">
              {label}（{context[k].length}）
            </Typography.Text>
            <CitationTable method={method} ctxKey={k} records={context[k]} />
          </div>
        );
      })}
    </>
  );
}
