# ResearchIDEA

单用户科研 IDEA 生成引擎 — 基于多 Agent 协作 + 双模型对抗的自动化研究构思平台。

## 核心功能

上传研究论文 PDF → 结构化解析 → 多 Agent 协作发现 research gap → 批量生成可执行科研 IDEA → 双模型对抗评审 → arXiv novelty 验证 → 实验规划

### 工作流 (8 节点)

```
landscape_surveyor (arXiv 文献调研)
        ↓
  method_reader (方法提取)
  evidence_reader (证据提取)         ← 并行
        ↓
  gap_synthesizer (Gap 综合)
        ↓
  idea_generator (IDEA 生成, qwen3.5-plus)
        ↓
  critic (对抗评审, qwen3.5-flash)   ← 双模型对抗
        ↓  ↺ regenerate loop
  novelty_checker (arXiv novelty 验证, qwen3.5-flash)
        ↓
  experiment_planner (实验规划)
```

### 双模型对抗

- **Model A (qwen3.5-plus)**: landscape 分析、IDEA 生成、实验规划等创造性/分析性任务
- **Model B (qwen3.5-flash)**: critic 评审、novelty 验证等独立审查任务
- 不同模型天然具有不同偏差，避免同一模型自我确认

## 技术栈

| 层 | 技术 |
|---|---|
| 后端框架 | FastAPI + SQLAlchemy (async) + Pydantic v2 |
| Agent 编排 | LangGraph (StateGraph + conditional edges) |
| LLM 网关 | LiteLLM Router (multi-provider routing + fallback) |
| LLM 提供商 | DashScope (阿里云) — qwen3.5-plus + qwen3.5-flash |
| 数据库 | PostgreSQL 16 + Redis 7 |
| PDF 解析 | PyMuPDF |
| 文献搜索 | arXiv API (async wrapper) |
| 前端 | Next.js 16 + React 19 + Tailwind CSS 4 + shadcn/ui v4 |
| 实时通信 | WebSocket (in-memory pub/sub) |

## 项目结构

```
ResearchIdea/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # Pydantic Settings (环境变量)
│   │   ├── database.py          # SQLAlchemy async engine
│   │   ├── api/                 # REST API 路由
│   │   │   ├── projects.py      # 项目 CRUD
│   │   │   ├── papers.py        # 论文上传/解析
│   │   │   ├── ideas.py         # IDEA 查询/状态管理
│   │   │   ├── runs.py          # 工作流运行管理
│   │   │   ├── llm_config.py    # LLM 配置 CRUD
│   │   │   └── ws.py            # WebSocket 实时进度
│   │   ├── agents/              # LangGraph Agent 节点
│   │   │   ├── state.py         # IdeaGenerationState TypedDict
│   │   │   ├── graph.py         # 工作流图定义
│   │   │   ├── utils.py         # extract_json (处理 thinking tags)
│   │   │   └── nodes/           # 8 个 Agent 节点
│   │   ├── llm_gateway/         # LLM 统一网关
│   │   │   ├── client.py        # UnifiedLLMClient (singleton)
│   │   │   ├── router.py        # LiteLLM Router 封装
│   │   │   ├── binding.py       # Agent-Model 绑定管理
│   │   │   └── models.py        # 网关数据类
│   │   ├── models/              # SQLAlchemy ORM (16 张表)
│   │   ├── schemas/             # Pydantic 响应 schemas
│   │   ├── services/            # 业务逻辑层
│   │   ├── tools/               # 外部工具 (arXiv API)
│   │   └── doc_processing/      # PDF 解析
│   ├── scripts/
│   │   └── seed_dual_model.py   # 双模型对抗初始化脚本
│   └── alembic/                 # 数据库迁移
├── frontend/
│   └── src/
│       ├── app/                 # Next.js Pages
│       ├── components/          # React 组件
│       └── lib/api.ts           # API 客户端 + WebSocket
├── data/                        # PostgreSQL/Redis 数据 + 论文文件
├── skills/                      # Claude Code Skills (18 个)
│   ├── idea-creator/            # IDEA 生成
│   ├── novelty-check/           # Novelty 验证
│   ├── research-lit/            # 文献综述
│   ├── paper-writing/           # 论文写作编排
│   └── ...                      # 更多技能
├── mcp-servers/                 # MCP 服务器
│   └── llm-chat/server.py       # 通用 LLM Chat (DashScope)
├── .claude/
│   └── settings.json            # MCP + Claude Code 配置
├── CLAUDE.md                    # Claude Code 项目上下文
├── docker-compose.yml           # 基础设施 (PG + Redis)
└── .env.example                 # 环境变量模板
```

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/health` | 健康检查 |
| `POST/GET` | `/api/projects` | 项目 CRUD |
| `POST` | `/api/projects/{id}/papers` | 上传论文 PDF |
| `POST` | `/api/papers/{id}/parse` | 解析论文 |
| `POST` | `/api/projects/{id}/runs` | 启动工作流 |
| `GET` | `/api/projects/{id}/runs` | 运行历史 |
| `WS` | `/api/runs/{id}/ws` | 实时进度推送 |
| `GET` | `/api/projects/{id}/ideas` | IDEA 列表 |
| `GET` | `/api/ideas/{id}` | IDEA 详情 (含 critic/novelty/experiment) |
| `PATCH` | `/api/ideas/{id}` | 更新 IDEA 状态 |
| `CRUD` | `/api/config/providers` | LLM Provider 管理 |
| `CRUD` | `/api/config/endpoints` | LLM Endpoint 管理 |
| `CRUD` | `/api/config/agent-bindings` | Agent-Model 绑定管理 |

完整 API 文档: 启动后端后访问 `http://localhost:8000/docs`

## 快速开始

```bash
# 1. 启动基础设施
docker compose up -d          # 或手动启动 PG + Redis，见 部署指南.md

# 2. 后端
cd backend
uv sync                       # 安装依赖
cp ../.env.example .env       # 调整数据库连接和 API key
alembic upgrade head          # 建表
python -m scripts.seed_dual_model  # 初始化双模型对抗配置
uvicorn app.main:app --port 8000

# 3. 前端
cd frontend
npm install
npm run dev                   # http://localhost:3000
```

详细部署步骤见 [部署指南.md](部署指南.md)。

## 使用流程

1. **创建项目** — 在首页新建研究项目，指定研究方向
2. **上传论文** — 拖拽上传相关研究领域的 PDF 论文
3. **解析论文** — 系统自动提取结构化内容 (方法/证据/章节)
4. **启动 IDEA 生成** — 选择论文 → 启动 8 节点工作流
5. **实时监控** — WebSocket 推送各节点进度和统计
6. **审阅 IDEA** — 查看生成的 IDEA，含:
   - 评审结果 (5 维度评审 + reviewer 最强反对意见)
   - Novelty 验证 (arXiv 文献比对 + 0-10 评分)
   - 实验计划 (baseline/dataset/metric/步骤)
7. **状态管理** — 标记 IDEA 为 draft/reviewed/accepted/rejected/archived

## Claude Code Skills (18 个)

项目集成了 [ARIS](Auto-claude-code-research-in-sleep) 的 Claude Code 技能，可在 Claude Code 中通过 `/skill-name` 直接调用。所有依赖外部 LLM 的技能已适配 DashScope (qwen3.5-plus)。

### 研究 IDEA 发现

| 技能 | 命令 | 说明 |
|------|------|------|
| Literature Review | `/research-lit` | 多源文献综述 (arXiv + 本地 PDF + Web 搜索) |
| Idea Creator | `/idea-creator` | 6 阶段 IDEA 生成 (landscape → brainstorm → filter → validate → pilot → report) |
| Novelty Check | `/novelty-check` | 多源 novelty 验证 (arXiv + 交叉比对) |
| Research Review | `/research-review` | 外部 LLM 深度评审 (qwen3.5-plus 多轮对话) |
| Idea Discovery | `/idea-discovery` | 端到端编排: research-lit → idea-creator → novelty-check → research-review |
| Research Pipeline | `/research-pipeline` | 完整研究生命周期: idea → 实现 → 实验 → review loop |

### 实验管理

| 技能 | 命令 | 说明 |
|------|------|------|
| Run Experiment | `/run-experiment` | 在本地/远程 GPU 部署实验 |
| Monitor Experiment | `/monitor-experiment` | 监控运行中的实验、收集结果 |
| Analyze Results | `/analyze-results` | 分析实验结果、生成对比表和统计 |
| Auto Review Loop | `/auto-review-loop-llm` | 自动多轮 review → fix → re-review 循环 |
| arXiv Search | `/arxiv` | 搜索、下载、摘要 arXiv 论文 |

### 论文写作

| 技能 | 命令 | 说明 |
|------|------|------|
| Paper Plan | `/paper-plan` | 从实验结论生成论文大纲 |
| Paper Figure | `/paper-figure` | 生成出版级别图表 |
| Paper Write | `/paper-write` | 逐章节生成 LaTeX (含 ICLR/NeurIPS/ICML 模板) |
| Paper Compile | `/paper-compile` | 编译 LaTeX → PDF，自动修错 |
| Paper Writing | `/paper-writing` | 端到端编排: plan → figure → write → compile → improvement |
| Improvement Loop | `/auto-paper-improvement-loop` | LLM review → fix → recompile，2 轮自动优化 |

### 工具

| 技能 | 命令 | 说明 |
|------|------|------|
| Feishu Notify | `/feishu-notify` | 飞书通知 (webhook 推送) |

### 外部 LLM 配置

Skills 通过 `llm-chat` MCP 服务器调用外部 LLM (默认 DashScope qwen3.5-plus)。
配置文件: `.claude/settings.json`，可切换为任意 OpenAI 兼容 API。

## 环境要求

- Python >= 3.12
- Node.js >= 18
- PostgreSQL >= 16
- Redis >= 7
- DashScope API Key (阿里云百炼)
