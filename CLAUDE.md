# ResearchIDEA Platform

## Project Overview

单用户科研 IDEA 生成引擎 — 基于多 Agent 协作 + 双模型对抗的自动化研究构思平台。

- **Backend**: FastAPI + SQLAlchemy (async) + LangGraph + LiteLLM，端口 8000
- **Frontend**: Next.js 16 + Tailwind + shadcn/ui，端口 3000
- **DB**: PostgreSQL (port 5432, user whr, trust auth) + Redis (port 6379)
- **LLM**: DashScope (阿里云) — qwen3.5-plus (创作) + qwen3.5-flash (评审)

## 关键路径

```
backend/app/agents/graph.py       — LangGraph 8 节点工作流
backend/app/agents/nodes/         — 各 Agent 节点实现
backend/app/llm_gateway/client.py — LLM 统一调用入口
backend/app/services/idea_service.py — 工作流执行 + 数据持久化
backend/app/tools/arxiv.py        — arXiv API 搜索工具
backend/scripts/seed_dual_model.py — 双模型对抗初始化
frontend/src/app/                 — Next.js 页面
frontend/src/lib/api.ts           — 前端 API 客户端
```

## 工作流

```
landscape_surveyor → method_reader + evidence_reader → gap_synthesizer
→ idea_generator (qwen3.5-plus) → critic (qwen3.5-flash) → novelty_checker (qwen3.5-flash)
→ experiment_planner → END
```

## 启动命令

```bash
# 基础设施
pg_ctl -D data/pg_data -l data/pg_data/logfile -o "-p 5432" start
redis-server --daemonize yes --port 6379 --dir data/redis_data

# 后端
cd backend && source .venv/bin/activate && uvicorn app.main:app --port 8000

# 前端
cd frontend && npm run dev
```

## API 概览

- `POST /api/projects` — 创建项目
- `POST /api/projects/{id}/papers` — 上传论文 PDF
- `POST /api/papers/{id}/parse` — 解析论文
- `POST /api/projects/{id}/runs` — 启动 IDEA 生成工作流
- `WS /api/runs/{id}/ws` — 实时进度推送
- `GET /api/projects/{id}/ideas` — IDEA 列表
- `GET /api/ideas/{id}` — IDEA 详情
- API 文档: http://localhost:8000/docs

## LLM 外部调用 (Cross-Model Review)

本项目配置了 `llm-chat` MCP 服务器，通过 `.claude/settings.json` 配置。
Skills 中可通过 `mcp__llm-chat__chat` 工具调用外部 LLM 进行交叉评审。

### 全局模型配置

Skills 中所有 `REVIEWER_MODEL` 均引用 `.claude/settings.json` 中的 `LLM_MODEL` 配置。
切换模型只需修改 `.claude/settings.json`，无需逐个修改 Skill 文件：

```
当前默认: qwen3.5-plus (DashScope)
可选切换: gpt-5.4 / gpt-4o / codex / deepseek-r1 / 任何 OpenAI 兼容模型
```

切换步骤：修改 `.claude/settings.json` 中的 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL` 三项即可。

## 编码规范

- Python: ruff, line-length 100, target Python 3.12
- TypeScript: ESLint + Next.js 规则
- qwen3.5 模型有 `<think>...</think>` 标签，用 `extract_json()` 处理
- SOCKS 代理会导致 httpx 问题，测试用 curl
