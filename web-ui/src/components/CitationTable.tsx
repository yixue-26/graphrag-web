import type { ReactNode } from "react";
import { Table, Tooltip } from "antd";
import type { ColumnsType } from "antd/es/table";
import { rowAnchorId, truncate } from "../lib/format";
import type { SearchMethod } from "../api/types";

type Row = Record<string, unknown>;

const PREFERRED: Record<string, string[]> = {
  entities: ["id", "title", "type", "description"],
  relationships: ["id", "source", "target", "description", "weight"],
  reports: ["id", "title", "content"],
  sources: ["id", "text"],
  claims: ["id", "subject", "object", "type", "status"],
};

function renderCell(v: unknown): ReactNode {
  if (v == null) return "";
  let s: string;
  if (typeof v === "string") {
    s = v;
  } else {
    try {
      s = JSON.stringify(v);
    } catch {
      s = String(v);
    }
  }
  // graphrag sometimes stores {"summary": "..."} as a JSON string
  if (s.startsWith("{")) {
    try {
      const o = JSON.parse(s);
      if (o && typeof o.summary === "string") s = o.summary;
    } catch {
      /* keep original */
    }
  }
  if (s.length <= 80) return s;
  return (
    <Tooltip title={s}>
      <span>{truncate(s, 12)}</span>
    </Tooltip>
  );
}

export function CitationTable({
  method,
  ctxKey,
  records,
}: {
  method: SearchMethod;
  ctxKey: string;
  records: Row[];
}) {
  if (!records.length) return null;
  const present = Object.keys(records[0]);
  const pref = (PREFERRED[ctxKey] ?? []).filter((c) => present.includes(c));
  const cols = pref.length ? pref : present;

  const columns: ColumnsType<Row> = cols.map((c) => ({
    title: c,
    dataIndex: c,
    key: c,
    render: (v: unknown) => renderCell(v),
    ellipsis: true,
  }));

  return (
    <Table<Row>
      size="small"
      rowKey={(_, i) => String(i)}
      columns={columns}
      dataSource={records}
      pagination={false}
      scroll={{ x: "max-content" }}
      style={{ marginTop: 8 }}
      onRow={(record, index) => ({
        id: rowAnchorId(method, ctxKey, record.id, index ?? 0),
      })}
    />
  );
}
