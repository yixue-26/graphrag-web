import { Checkbox, InputNumber, Select, Typography } from "antd";
import { useAppStore } from "../stores/useAppStore";
import type { SearchMethod } from "../api/types";

const METHOD_OPTIONS: { label: string; value: SearchMethod }[] = [
  { label: "Local · 本地图谱检索", value: "local" },
  { label: "Global · 全局社区检索", value: "global" },
  { label: "Drift · 漂移检索", value: "drift" },
  { label: "Basic · 基础 RAG", value: "basic" },
];

export function Sidebar() {
  const datasets = useAppStore((s) => s.datasets);
  const selectedDataset = useAppStore((s) => s.selectedDataset);
  const setDataset = useAppStore((s) => s.setDataset);
  const methods = useAppStore((s) => s.methods);
  const toggleMethod = useAppStore((s) => s.toggleMethod);
  const communityLevel = useAppStore((s) => s.communityLevel);
  const setCommunityLevel = useAppStore((s) => s.setCommunityLevel);

  const activeDataset = datasets.find((d) => d.key === selectedDataset);

  return (
    <div style={{ padding: 16, display: "flex", flexDirection: "column", gap: 20 }}>
      <div>
        <Typography.Title level={4} style={{ margin: 0 }}>GraphRAG 知识检索</Typography.Title>
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          前后端分离 · FastAPI + React
        </Typography.Text>
      </div>

      <div>
        <Typography.Text strong>数据集</Typography.Text>
        <Select
          value={selectedDataset ?? undefined}
          onChange={setDataset}
          style={{ width: "100%", marginTop: 6 }}
          placeholder="选择数据集"
          options={datasets.map((d) => ({ value: d.key, label: d.name }))}
        />
        {activeDataset && (
          <Typography.Paragraph type="secondary" style={{ marginTop: 8, marginBottom: 0, fontSize: 12 }}>
            {activeDataset.description}
          </Typography.Paragraph>
        )}
      </div>

      <div>
        <Typography.Text strong>检索方法</Typography.Text>
        <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 8 }}>
          {METHOD_OPTIONS.map((o) => (
            <Checkbox key={o.value} checked={methods.includes(o.value)} onChange={() => toggleMethod(o.value)}>
              {o.label}
            </Checkbox>
          ))}
        </div>
      </div>

      <div>
        <Typography.Text strong>社区层级</Typography.Text>
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>（留空=数据集默认）</Typography.Text>
        <InputNumber
          value={communityLevel ?? undefined}
          onChange={(v) => setCommunityLevel(typeof v === "number" ? v : null)}
          min={0}
          style={{ width: "100%", marginTop: 6 }}
          placeholder={activeDataset ? String(activeDataset.community_level) : ""}
        />
      </div>
    </div>
  );
}
