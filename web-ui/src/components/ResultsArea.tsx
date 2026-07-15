import { Alert, Empty } from "antd";
import { useAppStore } from "../stores/useAppStore";
import { TurnView } from "./TurnView";

export function ResultsArea() {
  const turns = useAppStore((s) => s.turns);
  const methods = useAppStore((s) => s.methods);
  const streaming = useAppStore((s) => s.streaming);
  const loading = useAppStore((s) => s.loading);
  const globalError = useAppStore((s) => s.globalError);

  const active = streaming || loading;

  return (
    <div style={{ flex: 1, overflowY: "auto", padding: "0 24px 16px" }}>
      {globalError && <Alert type="error" message={globalError} style={{ margin: "12px 0" }} showIcon />}
      {turns.length === 0 && !active && <Empty description="输入问题后开始对话，可连续追问" style={{ marginTop: 60 }} />}
      {turns.map((t) => (
        <TurnView key={t.id} turn={t} methods={methods} streaming={streaming} />
      ))}
    </div>
  );
}
