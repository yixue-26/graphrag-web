import { Typography } from "antd";
import { useDatasets } from "../hooks/useDatasets";
import { SearchBar } from "../components/SearchBar";
import { ResultsArea } from "../components/ResultsArea";

export function SearchPage() {
  useDatasets();
  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", minHeight: 0, flex: 1 }}>
      <div style={{ padding: "16px 24px 8px" }}>
        <Typography.Title level={4} style={{ margin: 0 }}>
          GraphRAG 知识检索 · 连续对话
        </Typography.Title>
      </div>
      <ResultsArea />
      <SearchBar />
    </div>
  );
}
