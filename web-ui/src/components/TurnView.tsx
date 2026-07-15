import { Col, Row } from "antd";
import { ResultCard } from "./ResultCard";
import type { Turn } from "../stores/useAppStore";
import type { SearchMethod } from "../api/types";

/** Render one conversational turn: the user's question + per-method answer cards. */
export function TurnView({ turn, methods, streaming }: { turn: Turn; methods: SearchMethod[]; streaming: boolean }) {
  const span = Math.floor(24 / methods.length);
  return (
    <div style={{ marginBottom: 24 }}>
      <div className="user-question">{turn.query}</div>
      <Row gutter={[16, 16]}>
        {methods.map((m) => (
          <Col key={m} xs={24} lg={span}>
            <ResultCard method={m} entry={turn.results[m]} streaming={streaming} />
          </Col>
        ))}
      </Row>
    </div>
  );
}
