import { Button, Input, Space, Tooltip, message } from "antd";
import { generateQuestions } from "../api/datasets";
import { useAppStore } from "../stores/useAppStore";

export function SearchBar() {
  const question = useAppStore((s) => s.question);
  const setQuestion = useAppStore((s) => s.setQuestion);
  const selectedDataset = useAppStore((s) => s.selectedDataset);
  const setGeneratedQuestions = useAppStore((s) => s.setGeneratedQuestions);
  const generatedQuestions = useAppStore((s) => s.generatedQuestions);
  const runSearch = useAppStore((s) => s.runSearch);
  const clearConversation = useAppStore((s) => s.clearConversation);
  const turns = useAppStore((s) => s.turns);
  const streaming = useAppStore((s) => s.streaming);
  const loading = useAppStore((s) => s.loading);

  const onSuggest = async () => {
    if (!selectedDataset) {
      message.warning("请先选择数据集");
      return;
    }
    try {
      const out = await generateQuestions({ dataset: selectedDataset, n: 5 });
      setGeneratedQuestions(out.questions);
    } catch (e) {
      message.error("生成建议问题失败：" + String(e));
    }
  };

  const submit = (stream: boolean) => {
    if (!question.trim()) {
      message.warning("请输入问题");
      return;
    }
    runSearch(stream);
  };

  return (
    <div style={{ borderTop: "1px solid #f0f0f0", padding: "16px 24px", background: "#fff" }}>
      {generatedQuestions.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 8 }}>
          {generatedQuestions.map((q, i) => (
            <span
              key={i}
              className="suggestion-chip"
              onClick={() => setQuestion(q)}
              style={{ cursor: "pointer" }}
            >
              {q}
            </span>
          ))}
        </div>
      )}
      <Input.TextArea
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="输入问题，回车发送（Shift+回车换行）。可基于上一轮答案连续追问。"
        autoSize={{ minRows: 1, maxRows: 5 }}
        onPressEnter={(e) => {
          if (!e.shiftKey) {
            e.preventDefault();
            submit(true);
          }
        }}
      />
      <Space wrap style={{ marginTop: 8 }}>
        <Button type="primary" loading={streaming || loading} onClick={() => submit(true)}>
          发送（流式）
        </Button>
        <Button loading={loading || streaming} onClick={() => submit(false)}>
          整页检索
        </Button>
        <Button onClick={onSuggest}>建议问题</Button>
        <Tooltip title="清空当前对话历史">
          <Button disabled={turns.length === 0} onClick={clearConversation}>
            清空对话
          </Button>
        </Tooltip>
      </Space>
    </div>
  );
}
