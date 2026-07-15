# graphrag-web

> 基于 [Microsoft GraphRAG](https://github.com/microsoft/graphrag) + 本地大模型（Ollama）的**知识检索 / 问答系统**，前后端分离架构（FastAPI + React + Nginx）。

支持多路检索算法并排对比、连续多轮对话（自动查询改写）、流式输出、可追溯引用，全本地 LLM 推理（GPU 加速，不依赖外部 API）。

---

## ✨ 功能特性

- **多路检索对比** — 同一问题同时跑 Basic / Local / Global / Drift 四种 GraphRAG 算法，并排对比答案。
- **连续对话（多轮 RAG）** — Local / Basic 支持多轮追问，后端自动把代词追问改写成独立问题（如"他的角色"→"Alex Mercer 的角色"）。
- **流式输出** — 答案逐字流式呈现（SSE）。
- **可追溯引用** — 答案中的 `[Data: Entities (4)]` 等标记可点击跳转到对应引用表行。
- **全本地 LLM** — Ollama 服务 qwen2.5:14b + nomic-embed-text，无需任何外部 API key。

## 🏗 架构

```
浏览器 ──▶ Nginx (:8501)
            ├─ 静态托管 React 构建产物 (web-ui/dist)
            ├─ /api/              ──▶ FastAPI/uvicorn (:8000) ──▶ GraphRAG 2.7
            └─ /api/search/stream (SSE)                          └─▶ Ollama (:11434, GPU)
```

| 组件 | 技术 |
|---|---|
| 后端 | FastAPI · Uvicorn · sse-starlette · Python 3.13 |
| 前端 | React 18 · TypeScript · Vite · Ant Design · Zustand |
| RAG | Microsoft GraphRAG 2.7（monorepo，parquet + LanceDB，**非 Neo4j**） |
| LLM | Ollama · qwen2.5:14b-32k（对话）· nomic-embed-text（向量） |
| 部署 | Nginx · systemd |

## 📁 目录结构

```
├── api-service/          后端 FastAPI（本项目自定义）
│   ├── app/              main / config / schemas / routers / services / utils
│   └── deploy/           systemd unit + nginx 配置
├── web-ui/               前端 React（本项目自定义）
│   └── src/              api / stores / components / pages / hooks / lib
├── projects/             数据集（含索引产物，开箱即用）
│   ├── listing.json
│   ├── operation-dulce/  示例数据集
│   └── novel-凡人修仙传/ 中文小说数据集
├── packages/             GraphRAG 上游源码（monorepo）
├── docs/                 GraphRAG 上游文档
├── 系统说明文档.md        ★ 系统详解（架构 / API / 数据模型 / 运维 / 坑点）
└── 从零部署指南.md        ★ 从裸机一步步部署的完整手册
```

## 📖 文档

- **[从零部署指南.md](从零部署指南.md)** — 在新服务器上从零搭建的完整步骤手册（推荐先读）
- **[系统说明文档.md](系统说明文档.md)** — 系统架构、API 接口、数据模型、运维、关键技术决策与已知坑

## 🚀 快速开始

详见 [从零部署指南.md](从零部署指南.md)。核心流程：

1. 准备 Ubuntu + NVIDIA GPU 服务器，装好 Docker + GPU 透传。
2. 用 uv 安装 GraphRAG monorepo（Python 3.12 venv）。
3. Docker 起 Ollama，拉 `qwen2.5:14b` + `nomic-embed-text`，建 32k 上下文变体。
4. 配置 `settings.yaml` 指向 Ollama，索引数据集。
5. 部署后端（systemd）+ 前端（`npm run build`）+ Nginx。
6. 访问 `http://<服务器IP>:8501/`。

## 🔑 关键技术决策

- **不用 Neo4j**：GraphRAG 以 parquet 表格 + LanceDB 向量库存"图"，查询时 pandas 内存处理。
- **`load_config` 绕过 chdir**：用 `set_cwd=False` + 路径绝对化，保证多数据集并发安全（见 `api-service/app/utils/config_loader.py`）。
- **SSE 帧分隔符 CRLF**：sse-starlette 发 `\r\n\r\n`，前端解析需先归一化再切帧。
- **多轮需查询改写**：GraphRAG 按当前 query embedding 检索，代词追问必须先改写。

完整坑点清单见 [系统说明文档.md](系统说明文档.md) 第 11 节。

## 📜 许可证

本仓库包含 Microsoft GraphRAG 上游源码（`packages/`、`docs/` 等，MIT 许可证，见 `LICENSE` 与 `GRAPHRAQ_UPSTREAM.md`）。自定义应用层（`api-service/`、`web-ui/`）同样按 MIT 发布。
