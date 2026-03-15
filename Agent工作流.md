对，你说得对。
**Plan-Solve 只是其中一种推理范式，不够支撑一个真正可落地的科研 Multi-Agent 系统。**

你需要的不是一个“Planner 先想一下、Solver 再做一下”的简单链路，而是一个**完整可行的 Agent 工作流体系**。这个体系要满足四件事：

1. 能覆盖不同科研任务，而不是只有一种流程
2. 能处理论文、图表、附录、历史记忆、用户约束
3. 能在生成、评审、修订、排序、实验规划之间形成闭环
4. 能在不同任务下切换不同 workflow，而不是固定流水线

下面我给你一套**完整 Agent 工作流设计**，可以直接作为你系统设计文档里的“Agent Workflow Design”章节。

---

# 1. 设计目标

本平台的 Agent 工作流，不是为了“模拟一个会聊天的研究组”，而是为了：

> **把科研问题分解成可执行步骤，让多个 Agent 在统一状态、统一证据和统一约束下，稳定地产出高质量科研 IDEA。**

所以工作流设计必须满足以下要求：

* 任务可拆分
* 中间产物结构化
* 节点之间可组合
* 支持并行和回退
* 支持 critic/veto
* 支持 revision
* 支持 portfolio 输出
* 支持 proposal/experiment 扩展

---

# 2. 工作流系统的总体结构

我建议把整个 Agent Workflow System 设计成三层：

## 2.1 元控制层（Meta Control Layer）

负责决定“这次要跑哪条工作流”。

包括：

* Task Interpreter
* Workflow Planner
* Workflow Router
* Budget Controller
* Stop Controller

这一层不直接产出 idea，它负责选路。

---

## 2.2 任务执行层（Execution Layer）

负责真正读论文、找 gap、生成 idea、做评审、做修订。

包括：

* Reader 类 Agent
* Synthesizer 类 Agent
* Generator 类 Agent
* Critic 类 Agent
* Judge 类 Agent
* Planner/Writer 类 Agent

这一层是核心生产层。

---

## 2.3 记忆与状态层（Memory & State Layer）

负责让所有 workflow 在同一个研究空间内运行。

包括：

* Project Memory
* Paper Memory
* Evidence Memory
* Idea Memory
* Critic Memory
* Dead-end Memory
* Preference Memory
* Run State

没有这一层，workflow 只会变成一次性对话。

---

# 3. Agent 角色总表

我建议 Agent 不是越多越好，而是**按职责分层清晰**。
完整系统建议保留 16 个左右的标准角色，其中常驻 10 个，按需启用 6 个。

---

## 3.1 控制类 Agent

### 3.1.1 Task Interpreter

作用：

* 解析用户任务
* 判断任务类型
* 识别输入材料
* 提取用户显式目标与约束

输入：

* 用户请求
* 当前项目上下文
* 记忆摘要

输出：

* Task Spec

---

### 3.1.2 Workflow Planner

作用：

* 根据任务类型选择最合适 workflow
* 决定启用哪些 Agent
* 确定运行阶段、预算、停止条件
* 生成执行图

输入：

* Task Spec
* 项目约束
* 模型可用性
* 历史成功/失败模式

输出：

* Workflow Plan

---

### 3.1.3 Workflow Router

作用：

* 将 workflow plan 转换为具体执行路径
* 决定节点是否并行
* 决定是否启用 revision
* 决定是否进入 proposal 扩展

输入：

* Workflow Plan
* 当前运行状态

输出：

* Executable Graph

---

### 3.1.4 Budget Controller

作用：

* 控制最大轮数
* 控制最大候选 idea 数
* 控制高成本模型调用次数
* 控制总 token / latency / budget

---

### 3.1.5 Stop Controller

作用：

* 判断什么时候结束运行
* 判断是否需要继续修订
* 判断是否已经得到足够好的 portfolio

---

## 3.2 阅读与证据类 Agent

### 3.2.1 Method Reader

负责：

* 解析论文方法
* 提取模块、loss、训练策略、推理流程
* 生成 Mechanism Card

---

### 3.2.2 Evidence Reader

负责：

* 阅读图表、ablation、failure case、appendix
* 生成 Evidence Card
* 识别高价值 supporting / limitation / failure 证据

---

### 3.2.3 Limitation Reader

负责：

* 聚焦 limitations、discussion、future work
* 识别强假设、未解决问题、失效场景

---

### 3.2.4 Evaluation Reader

负责：

* 阅读 datasets、metrics、baselines、ablation
* 识别实验设计不足、评测空白、benchmark 机会

---

### 3.2.5 Related Work Reader

负责：

* 对齐相似论文路线
* 识别竞争方法
* 帮助 novelty critic 使用

---

### 3.2.6 Memory Retriever

负责：

* 检索历史 idea
* 检索 dead-end memory
* 检索用户偏好和项目主线
* 给运行提供上下文

---

## 3.3 综合与生成类 Agent

### 3.3.1 Gap Synthesizer

负责：

* 综合 reader 输出
* 形成共同 limitation、冲突、研究张力、机会点
* 输出 Gap Card

---

### 3.3.2 Conservative Generator

负责：

* 生成低风险、可执行、低成本方向
* 适合 baseline 改进与快速验证

---

### 3.3.3 Novel Generator

负责：

* 生成高创新方向
* 更强调机制重组、非常规组合和新颖性

---

### 3.3.4 Transfer Generator

负责：

* 做跨任务、跨领域、跨范式机制迁移
* 适合生成“借机制”的方向

---

### 3.3.5 Benchmark Generator

负责：

* 生成数据集、评测协议、鲁棒性分析和 benchmark 型方向

---

### 3.3.6 Mutation Generator

负责：

* 基于 Method Mutation Engine 做模块替换、组合、重排
* 适合系统化搜索而不是自由脑暴

---

### 3.3.7 Revision Agent

负责：

* 针对 critic 意见做定向修订
* 不重新生成全部内容，只修具体问题

---

## 3.4 评审与收敛类 Agent

### 3.4.1 Novelty Critic

负责：

* 判断 idea 是否和已有工作过近
* 判断是不是换皮重述
* 判断真正创新点是否成立

---

### 3.4.2 Evidence Critic

负责：

* 判断是否有足够论文证据支撑
* 判断 hypothesis 是否 grounded

---

### 3.4.3 Feasibility Critic

负责：

* 判断实现复杂度、资源依赖、算力需求、数据依赖
* 判断是否真的做得动

---

### 3.4.4 Experiment Critic

负责：

* 判断 baseline、dataset、metric、ablation 是否清晰
* 判断是否能形成最小验证实验

---

### 3.4.5 Narrative Critic

负责：

* 判断 scientific question 是否成立
* 判断 contribution 类型和投稿叙事是否成立

---

### 3.4.6 Risk Critic

负责：

* 判断失败风险
* 判断方向是否过度依赖强假设
* 判断失败后是否还有发表价值

---

### 3.4.7 Judge / Ranker

负责：

* 汇总 critic 结果
* 做 veto、pairwise ranking、portfolio 去重和多样性重排
* 输出 final top-k

---

### 3.4.8 Experiment Planner

负责：

* 给通过的 idea 生成最小实验计划

---

### 3.4.9 Proposal Writer

负责：

* 将 top idea 展开为开题/立项/proposal 草稿

---

# 4. 统一状态对象

所有 workflow 必须共享同一套状态对象。
这是整个系统能不能稳定的核心。

---

## 4.1 全局运行状态 RunState

建议至少包含：

* task_spec
* workflow_plan
* enabled_agents
* input_papers
* project_constraints
* retrieved_memory
* paper_cards
* mechanism_cards
* evidence_cards
* gap_cards
* candidate_ideas
* critic_results
* revised_ideas
* final_portfolio
* experiment_plans
* proposal_drafts
* run_metrics
* stop_reason

---

## 4.2 中间对象统一格式

所有节点都只读写统一结构对象，不直接传递随意自然语言。

核心对象包括：

* TaskSpec
* WorkflowPlan
* PaperCard
* MechanismCard
* EvidenceCard
* GapCard
* IdeaCard
* CriticResult
* ExperimentPlan
* ProposalDraft

---

# 5. 标准工作流族（Workflow Families）

下面是我建议的**完整可行工作流体系**。
不是一条流，而是一组可切换 workflow family。

---

## 5.1 Workflow A：Fast Scan Workflow

### 目标

快速扫描论文集，给出一批保守且可执行的 idea。

### 适用场景

* 用户刚进入某个方向
* 想快速得到可做的方向
* 更重视 feasibility

### 启用 Agent

Task Interpreter
Workflow Planner
Memory Retriever
Method Reader
Evidence Reader
Limitation Reader
Conservative Generator
Feasibility Critic
Experiment Critic
Judge
Experiment Planner

### 执行流程

1. 解析任务与约束
2. 检索项目记忆与失败记忆
3. 阅读方法与 limitation
4. 快速抽取证据
5. 保守生成一批候选方向
6. feasibility + experiment 双 critic
7. judge 输出 top-k
8. 为 top-k 生成最小实验计划

### 输出

* 5~10 条低风险方向
* 3 条左右通过 critic 的路线
* 每条附最小实验计划

### 特点

最适合 MVP，也最适合研究生日常使用。

---

## 5.2 Workflow B：Gap Mining Workflow

### 目标

先发现领域 gap，再围绕 gap 生成 idea。

### 适用场景

* 多篇论文
* 希望系统不是只改模块，而是真正找 research gap

### 启用 Agent

Task Interpreter
Workflow Planner
Memory Retriever
Method Reader
Evidence Reader
Limitation Reader
Evaluation Reader
Related Work Reader
Gap Synthesizer
Conservative Generator
Novel Generator
Evidence Critic
Novelty Critic
Judge
Experiment Planner

### 执行流程

1. 多篇论文并行阅读
2. 提取方法、局限性、实验与失败模式
3. gap synthesizer 生成：

   * 共同 limitation
   * 方法 trade-off
   * 评测缺口
   * 组合机会
4. 基于 gap 生成 idea
5. novelty + evidence critic 双重筛选
6. judge 形成 gap-driven portfolio
7. experiment planner 只处理通过者

### 输出

* gap map
* 每个 gap 对应的候选 idea
* 通过后的 top portfolio

### 特点

这是最适合“找新方向”的主工作流。

---

## 5.3 Workflow C：Method Composition Workflow

### 目标

围绕机制层做组合创新，而不是只做 gap summarization。

### 适用场景

* 输入多篇互补论文
* 用户强调“组合创新”“机制融合”

### 启用 Agent

Method Reader
Evidence Reader
Related Work Reader
Gap Synthesizer
Mutation Generator
Novel Generator
Novelty Critic
Feasibility Critic
Judge
Experiment Planner

### 执行流程

1. 读取多篇论文的 mechanisms
2. 构建机制对齐表
3. mutation generator 生成：

   * 替换
   * 组合
   * 重排
   * 训练/推理迁移
4. novelty critic 去掉简单拼接
5. feasibility critic 过滤缝合怪
6. judge 输出组合型 portfolio
7. experiment planner 规划验证路线

### 输出

* module composition candidates
* top-k compositional ideas

### 特点

适合做“更像研究设计”的方向探索。

---

## 5.4 Workflow D：Idea Review Workflow

### 目标

用户已有想法，系统只负责审查、质疑和修订。

### 适用场景

* 用户已经有一个草案
* 想判断值不值得做
* 想知道怎么补强

### 启用 Agent

Task Interpreter
Memory Retriever
Related Work Reader
Evidence Retriever
Novelty Critic
Evidence Critic
Feasibility Critic
Experiment Critic
Narrative Critic
Revision Agent
Judge

### 执行流程

1. 输入已有 idea
2. 检索相关论文与历史 dead-end memory
3. 多 critic 并行评审
4. 汇总 pass/fail/veto
5. 对可修方案调用 revision
6. judge 输出：

   * 通过
   * 修订后通过
   * 否决

### 输出

* structured review report
* revised version
* risk summary

### 特点

非常实用，建议做成独立入口。

---

## 5.5 Workflow E：Novelty Exploration Workflow

### 目标

探索高风险高收益方向。

### 适用场景

* 用户想要更激进方向
* 容忍失败率高
* 更重视 novelty

### 启用 Agent

Task Interpreter
Workflow Planner
Method Reader
Evidence Reader
Gap Synthesizer
Novel Generator
Transfer Generator
Mutation Generator
Novelty Critic
Risk Critic
Narrative Critic
Judge
Experiment Planner

### 执行流程

1. 找高张力 gap
2. 高多样性生成
3. novelty/risk/narrative critic 三重审查
4. judge 输出 high-risk portfolio
5. experiment planner 只保留 minimal exploration plans

### 输出

* high-risk / high-reward ideas
* 风险解释
* 最小探索实验

### 特点

不适合默认模式，但非常适合高级研究用户。

---

## 5.6 Workflow F：Benchmark & Evaluation Workflow

### 目标

不一定改方法，而是寻找评测协议、鲁棒性、benchmark、failure analysis 型方向。

### 适用场景

* 某方向方法已经很多
* 用户想做 evaluation / benchmark / analysis 型论文

### 启用 Agent

Evaluation Reader
Evidence Reader
Limitation Reader
Benchmark Generator
Feasibility Critic
Narrative Critic
Judge
Proposal Writer

### 执行流程

1. 读取 datasets、metrics、ablation、failure analysis
2. 识别评测不足与 benchmark 缺口
3. 生成 benchmark/evaluation ideas
4. 检查是否有明确研究贡献
5. 直接输出 proposal 级结果

### 输出

* benchmark protocol idea
* robustness evaluation plan
* analysis paper proposal

### 特点

这是很多系统容易漏掉但实际很实用的 workflow。

---

## 5.7 Workflow G：Experiment Compression Workflow

### 目标

把已有 top idea 压缩成最小实验可执行路线。

### 适用场景

* 用户已有较成熟 idea
* 想尽快进入实验阶段

### 启用 Agent

Memory Retriever
Feasibility Critic
Experiment Critic
Experiment Planner
Risk Critic

### 执行流程

1. 读取选中 idea
2. 验证 feasibility 与 experiment clarity
3. 设计：

   * 最小 baseline
   * 最小改动点
   * 最小 dataset
   * 最小 metric
   * 两周实验路线
4. 输出 fallback 路线

### 输出

* experiment task plan
* fallback plan
* risk checkpoints

### 特点

非常适合把产品从“想法工具”推进到“执行工具”。

---

## 5.8 Workflow H：Proposal Expansion Workflow

### 目标

将 top ideas 展开成研究提案、开题材料或组会稿。

### 适用场景

* 用户已经选中 1~3 条 idea
* 想要可汇报文档

### 启用 Agent

Memory Retriever
Narrative Critic
Experiment Planner
Proposal Writer
Judge

### 执行流程

1. 读取选中的 idea 和支持证据
2. 补全 narrative chain
3. 形成 contribution 列表
4. 写 method sketch
5. 写 experiment plan
6. 输出 proposal 文稿

### 输出

* research proposal
* 开题草稿
* 组会汇报框架

---

# 6. 工作流选择逻辑

Workflow Planner 需要根据任务自动选路。

建议按以下规则：

### 输入论文少、目标是快速改进

走 A：Fast Scan Workflow

### 输入论文多、目标是找领域空白

走 B：Gap Mining Workflow

### 强调机制组合和融合创新

走 C：Method Composition Workflow

### 用户已有想法，需要评估

走 D：Idea Review Workflow

### 强调高创新、高风险

走 E：Novelty Exploration Workflow

### 强调 benchmark / evaluation

走 F：Benchmark & Evaluation Workflow

### 已经有 top idea，要快速开做

走 G：Experiment Compression Workflow

### 已有 top idea，要写方案

走 H：Proposal Expansion Workflow

---

# 7. 工作流之间的公共控制机制

为了让整个系统可控，所有 workflow 都要共用这些机制。

---

## 7.1 预算控制

每次运行必须有：

* 最大 agent 轮数
* 最大候选 idea 数
* 最大多模态调用数
* 最大高成本模型调用数

---

## 7.2 停止条件

支持：

* 已有足够通过的 idea
* 所有候选被 veto
* 连续两轮没有质量提升
* 超出预算
* 用户选定输出即可停止

---

## 7.3 去重机制

在 candidate ideas 阶段做：

* 文本语义去重
* 机制层去重
* gap 层去重

---

## 7.4 多样性重排

Judge 输出前要确保 portfolio 里保留不同桶：

* 保守型
* 组合型
* 高新颖型
* benchmark 型
* 低成本型

---

## 7.5 Revision 机制

不是所有失败 idea 都修。

建议分三类：

* 明显无效 → 直接 veto
* 可补强 → revision
* 已经足够好 → 直接进入 judge

---

# 8. 节点输入输出规范

每个 Agent 节点都要有清晰 I/O。

---

## 8.1 Reader 类

输入：

* 论文片段
* 图表页
* 项目上下文

输出：

* PaperCard / MechanismCard / EvidenceCard / LimitationSummary

---

## 8.2 Synthesizer 类

输入：

* Reader outputs
* Related work
* Project memory

输出：

* GapCards
* OpportunityMap
* ConflictMap

---

## 8.3 Generator 类

输入：

* GapCards
* MechanismCards
* Constraints
* Dead-end memory
* Preference memory

输出：

* IdeaCards

---

## 8.4 Critic 类

输入：

* IdeaCard
* EvidenceCard
* History
* Similar works

输出：

* CriticResult

---

## 8.5 Judge 类

输入：

* IdeaCards
* CriticResults
* PreferenceMemory

输出：

* FinalPortfolio
* Ranking
* StopDecision

---

## 8.6 Planner / Writer 类

输入：

* FinalPortfolio / SelectedIdea
* Evidence
* Constraints

输出：

* ExperimentPlan / ProposalDraft

---

# 9. 推荐的系统主图

你后续实现时，可以把完整系统理解为“主图 + 子工作流”。

主图如下：

```text
Task Intake
  ↓
Task Interpreter
  ↓
Workflow Planner
  ↓
Workflow Router
  ↓
Memory Retriever
  ↓
[Readers Parallel]
  ↓
Gap Synthesizer
  ↓
[Generators Parallel]
  ↓
[Critics Parallel]
  ↓
Veto / Revision Branch
  ↓
Judge / Ranker
  ↓
Experiment Planner
  ↓
Proposal Writer (optional)
```

不同 workflow 的区别不是换掉整个系统，而是：

* 启用哪些 reader
* 启用哪些 generator
* 启用哪些 critic
* 是否有 revision
* 是否进入 experiment / proposal 阶段

---

# 10. MVP 推荐工作流组合

第一版不要全做。
建议先做下面 4 条：

### 必做

* A Fast Scan Workflow
* B Gap Mining Workflow
* D Idea Review Workflow
* G Experiment Compression Workflow

这四条已经覆盖：

* 单篇改进
* 多篇找 gap
* 审查已有想法
* 将想法落地成实验

### 第二阶段再做

* C Method Composition Workflow
* E Novelty Exploration Workflow
* F Benchmark & Evaluation Workflow
* H Proposal Expansion Workflow

---

# 11. 最终结论

你需要的不是一个“Plan-Solve Agent”，而是一个：

> **以 Workflow Planner 为总控、以结构化中间对象为状态、以多个可切换工作流为核心、以 critic/revision/judge 为闭环的完整科研 Agent Workflow System。**

真正决定系统质量的不是 Agent 数量，而是这四点：

1. **有没有明确的 workflow family**
2. **每条 workflow 的节点和产物是否清晰**
3. **是否有 critic/veto/revision 闭环**
4. **是否有统一记忆和统一状态层**

如果这套工作流体系做好了，你的平台才不是”多个模型轮流说话”，而是真正能稳定地产出大量**可执行科研 IDEA**的系统。

---

# 12. 当前实现状态

> 以下内容描述截至 2026-03 的系统实际实现情况，作为上述理论设计的落地参照。

---

## 12.1 已实现的 LangGraph 工作流

当前实现了一条**8 节点 LangGraph 工作流**，对应上述 **Workflow B (Gap Mining)** 的核心路径：

```
START
  ↓
landscape_surveyor   ← arXiv API 搜索 + 领域全景扫描
  ↓
method_reader        ← 解析论文方法，生成 MechanismCard
  ↓
evidence_reader      ← 解析实验证据，生成 EvidenceCard
  ↓
gap_synthesizer      ← 综合 gap，生成 GapCard
  ↓
idea_generator       ← 基于 gap 生成候选 IDEA（多条）
  ↓
critic               ← 逐条评审：pass / revise / reject
  ↓                     ↘ (revise 且无 pass) → idea_generator 重新生成
  ↓                     ↗ (max_iterations 到达 或 有 pass)
novelty_checker      ← arXiv + 语义检索验证新颖性
  ↓
experiment_planner   ← 为通过的 IDEA 生成最小实验计划
  ↓
END
```

### 条件分支

`critic` 之后有条件边：
- 若所有 IDEA 被判 `revise` 且无 `pass`：回到 `idea_generator` 重新生成（最多 `max_iterations` 轮）
- 否则：进入 `novelty_checker`

### 对应代码

| 组件 | 文件 |
|------|------|
| 工作流图定义 | `backend/app/agents/graph.py` |
| 状态对象 | `backend/app/agents/state.py` → `IdeaGenerationState` |
| landscape_surveyor | `backend/app/agents/nodes/landscape_surveyor.py` |
| method_reader | `backend/app/agents/nodes/method_reader.py` |
| evidence_reader | `backend/app/agents/nodes/evidence_reader.py` |
| gap_synthesizer | `backend/app/agents/nodes/gap_synthesizer.py` |
| idea_generator | `backend/app/agents/nodes/idea_generator.py` |
| critic | `backend/app/agents/nodes/critic.py` |
| novelty_checker | `backend/app/agents/nodes/novelty_checker.py` |
| experiment_planner | `backend/app/agents/nodes/experiment_planner.py` |
| arXiv 工具 | `backend/app/tools/arxiv.py` |
| 工作流执行 + 持久化 | `backend/app/services/idea_service.py` |

---

## 12.2 双模型对抗（Dual-Model Adversarial）

通过 `AgentModelBinding` 数据库表实现模型路由，**Agent 节点代码无需感知模型差异**。

### 模型分工

| 角色 | 模型 | Agent 节点 |
|------|------|-----------|
| **Model A（创作）** | qwen3.5-plus | landscape_surveyor, method_reader, evidence_reader, gap_synthesizer, idea_generator, experiment_planner |
| **Model B（评审）** | qwen3.5-flash | critic, novelty_checker |

### 工作原理

```
Agent 节点 → llm_client.generate(agent_name=”critic”)
               ↓
         BindingManager 查 AgentModelBinding 表
               ↓
         primary_endpoint_id → LLMEndpoint(qwen3.5-flash)
               ↓
         LiteLLM Router → DashScope API
```

- 每个 Binding 有 `secondary_endpoint_ids` 作为 fallback
- 切换模型只需修改数据库记录，不改代码
- 初始化脚本：`cd backend && python -m scripts.seed_dual_model`

### 设计目的

- **避免确认偏差**：生成和评审使用不同模型，防止”自己审自己”
- **成本优化**：flash 模型更快更便宜，适合大量评审任务
- **可扩展**：未来可引入更多模型（如 deepseek-r1 做深度推理）

---

## 12.3 统一状态对象（IdeaGenerationState）

对应第 4 章设计，当前实现的状态对象包含 20 个字段：

```python
class IdeaGenerationState(TypedDict):
    project_id: str
    run_id: str
    paper_ids: list[str]
    parsed_papers: list[dict]
    landscape_map: LandscapeMap                          # arXiv 全景扫描结果
    retrieved_memories: list[dict]                        # 跨 Run 记忆召回
    methods: Annotated[list[MethodInfo], add]             # MechanismCard 集合（可累加）
    evidence: Annotated[list[EvidenceInfo], add]          # EvidenceCard 集合（可累加）
    limitations: Annotated[list[LimitationInfo], add]     # Limitation 集合（可累加）
    evaluations: Annotated[list[EvaluationInfo], add]     # Evaluation 集合（可累加）
    gaps: Annotated[list[GapInfo], add]                   # GapCard 集合（可累加）
    raw_ideas: list[RawIdea]                              # 每轮替换
    conservative_ideas: list[RawIdea]                     # Conservative Generator 输出
    novel_ideas: list[RawIdea]                            # Novel Generator 输出
    critiqued_ideas: list[CritiquedIdea]                  # 每轮替换
    judge_verdicts: list[JudgeVerdict]                    # Judge 排名结果
    revised_ideas: list[RawIdea]                          # Revision Agent 输出
    novelty_results: Annotated[list[NoveltyResult], add]  # 可累加
    experiment_plans: Annotated[list[ExperimentPlan], add] # 可累加
    iteration_count: int
    max_iterations: int
    current_step: str
    errors: Annotated[list[str], add]                     # 可累加
```

### 结构化中间对象

| 对象 | 对应设计概念 | 字段 |
|------|------------|------|
| `MethodInfo` | MechanismCard | paper_id, method_name, key_steps, assumptions, limitations |
| `EvidenceInfo` | EvidenceCard | paper_id, evidence_type, strength, limitations |
| `LimitationInfo` | — | paper_id, limitation, context, severity |
| `EvaluationInfo` | — | paper_id, datasets, metrics, baselines, main_results |
| `GapInfo` | GapCard | gap_id, description, gap_type, importance, related_methods |
| `RawIdea` | IdeaCard | idea_id, title, problem_statement, proposed_method, contribution_type, risk_level, estimated_effort |
| `CritiquedIdea` | CriticResult | 继承 RawIdea + feasibility_score, verdict, reviewer_objection |
| `JudgeVerdict` | — | idea_id, rank, final_verdict, aggregated_score, reasoning, critic_summaries |
| `NoveltyResult` | — | novelty_score, closest_work, differentiation, recommendation, positioning |
| `ExperimentPlan` | ExperimentPlan | datasets, baselines, metrics, steps, expected_outcomes |
| `LandscapeMap` | — | sub_directions, gaps_identified, open_problems, arxiv_papers |

---

## 12.4 Claude Code Skills 层

除 LangGraph 后端工作流外，项目还集成了 **18 个 Claude Code Skills**，覆盖研究全生命周期。这些 Skills 在 Claude Code 终端中通过 `/skill-name` 调用，是对后端 Agent 工作流的**补充和延伸**。

### Skills vs 后端 Agent 工作流

| 维度 | 后端 Agent 工作流 | Claude Code Skills |
|------|------------------|-------------------|
| 运行环境 | FastAPI 服务端 | Claude Code 终端 |
| 触发方式 | API 调用 (`POST /api/projects/{id}/runs`) | 命令行 `/skill-name` |
| 模型 | qwen3.5-plus / qwen3.5-flash (LiteLLM) | Claude Code 主模型 + REVIEWER_MODEL (llm-chat MCP) |
| 状态管理 | IdeaGenerationState (LangGraph) | 基于文件系统 |
| 适用场景 | 标准化 IDEA 生成流水线 | 研究评审、论文写作、实验管理等拓展任务 |

### Skills 分类

| 类别 | 技能 | 命令 |
|------|------|------|
| **研究 IDEA** | 文献综述 / IDEA 生成 / Novelty 校验 / 外部评审 / IDEA 发现 / 全流程 | `/research-lit` `/idea-creator` `/novelty-check` `/research-review` `/idea-discovery` `/research-pipeline` |
| **实验管理** | 部署实验 / 监控 / 结果分析 / 自动 review 循环 / arXiv 搜索 | `/run-experiment` `/monitor-experiment` `/analyze-results` `/auto-review-loop-llm` `/arxiv` |
| **论文写作** | 大纲 / 图表 / 逐章生成 / 编译 / 端到端 / 自动优化 | `/paper-plan` `/paper-figure` `/paper-write` `/paper-compile` `/paper-writing` `/auto-paper-improvement-loop` |
| **工具** | 飞书通知 | `/feishu-notify` |

### 模型配置

所有 Skills 的 `REVIEWER_MODEL` 统一由 `.claude/settings.json` 中的 `LLM_MODEL` 配置决定。**切换模型只需修改一处**：

```json
// .claude/settings.json
{
  “mcpServers”: {
    “llm-chat”: {
      “env”: {
        “LLM_API_KEY”: “your-api-key”,
        “LLM_BASE_URL”: “https://dashscope.aliyuncs.com/compatible-mode/v1”,
        “LLM_MODEL”: “qwen3.5-plus”  ← 改这里即可（gpt-5.4 / codex / deepseek-r1 均可）
      }
    }
  }
}
```

---

## 12.5 理论设计 → 实现映射

| 理论设计 (§1-11) | 当前实现 | 状态 |
|------------------|---------|------|
| **元控制层** (§2.1) | 工作流注册表 + 前端选择器 | **部分实现** |
| Task Interpreter | 前端项目创建 + 论文上传 | 简化实现 |
| Workflow Planner / Router | `workflows/__init__.py` 注册表 + `GET /api/workflows` | **已实现** |
| Budget Controller | `max_iterations` 参数 | 简化实现 |
| Stop Controller | `_should_revise_or_proceed()` 条件边 | **已实现** |
| **执行层** (§2.2) | 19 个 Agent 节点 | **已实现** |
| Method Reader | `method_reader_node` | **已实现** |
| Evidence Reader | `evidence_reader_node` | **已实现** |
| Limitation Reader | `limitation_reader_node` (独立) | **已实现** |
| Evaluation Reader | `evaluation_reader_node` (独立) | **已实现** |
| Gap Synthesizer | `gap_synthesizer_node` | **已实现** |
| Conservative Generator | `conservative_generator_node` (独立) | **已实现** |
| Novel Generator | `novel_generator_node` (独立) | **已实现** |
| Novelty Critic | `novelty_critic_node` (并行 critic) | **已实现** |
| Feasibility Critic | `feasibility_critic_node` (并行 critic) | **已实现** |
| General Critic | `critic_node` (含 feasibility + evidence + narrative) | **已实现** |
| Judge / Ranker | `judge_node` (独立，汇总 critic 输出排名) | **已实现** |
| Experiment Planner | `experiment_planner_node` | **已实现** |
| Revision Agent | `revision_agent_node` (定向修订，非全量重生成) | **已实现** |
| Landscape Surveyor | `landscape_surveyor_node` (arXiv API) | **已实现** |
| Novelty Checker | `novelty_checker_node` (arXiv + 向量检索) | **已实现** |
| Memory Retriever | `memory_retriever_node` (recency + 语义检索) | **已实现** |
| **记忆层** (§2.3) | Memory 系统 + 向量语义检索 | **已实现** |
| Project Memory | `memories` 表 + CRUD API + 向量嵌入 | **已实现** |
| Dead-end Memory | 自动写入（rejected idea → dead_end 记忆） | **已实现** |
| Preference Memory | 用户手动创建偏好记忆 | **已实现** |
| Critic Memory | 自动写入（common_weaknesses 聚合） | **已实现** |
| Idea Memory | 自动写入（passed idea → idea 记忆） | **已实现** |
| **向量检索层** | pgvector + HNSW 索引 + DashScope Embedding | **已实现** |
| 论文语义检索 | `paper_embeddings` 表 + 自动 embed on parse | **已实现** |
| Idea 语义检索 | `idea_embeddings` 表 + 自动 embed on save | **已实现** |
| 记忆语义检索 | `memory_embeddings` 表 + memory_retriever 语义召回 | **已实现** |
| Idea 去重 | `find_duplicate_ideas()` 向量相似度检查 | **已实现** |
| **Workflow A: Fast Scan** | 9 节点线性流水线 | **已实现** |
| **Workflow B: Gap Mining** | 17 节点并行+修订循环流水线 | **已实现** |
| **Workflow C: Method Composition** | — | 未实现 |
| **Workflow D: Idea Review** | 6 节点并行 critic 流水线 | **已实现** |
| **Workflow E: Novelty Exploration** | — | 未实现 |
| **Workflow F: Benchmark** | — | 未实现 |
| **Workflow G: Experiment Compression** | — | 未实现 |
| **Workflow H: Proposal Expansion** | `/paper-writing` Skill | Skill 补充 |
| **双模型对抗** | 16 bindings: qwen3.5-plus (11) + qwen3.5-flash (5) | **已实现** |
| **Claude Code Skills** | 18 个 Skills | **已实现** |

---

## 12.6 三种工作流拓扑详解

### Fast Scan (9 节点, ~4 分钟)

最快的工作流，跳过 arXiv 搜索和 novelty 验证。

```
memory_retriever → method_reader → evidence_reader → gap_synthesizer
→ conservative_generator → prepare_ideas → feasibility_critic
→ judge → experiment_planner → END
```

### Gap Mining (17 节点, ~10 分钟)

最全面的工作流，含并行执行和修订循环：

```
memory_retriever → landscape_surveyor
→ [method_reader, limitation_reader, evaluation_reader]  (并行 fan-out)
→ gap_synthesizer                                        (fan-in)
→ [conservative_generator, novel_generator]              (并行 fan-out)
→ merge_ideas                                            (fan-in)
→ [novelty_critic, feasibility_critic]                   (并行 fan-out)
→ judge                                                  (fan-in)
→ [条件判断: revise → increment → revision_agent → inject_revised → 回到 novelty_critic]
→ [条件判断: proceed → novelty_checker]
→ experiment_planner → END
```

**并行执行**：LangGraph StateGraph 自动处理 fan-out/fan-in，3 个 reader、2 个 generator、2 个 critic 分别并行执行。

### Idea Review (6 节点, ~2 分钟)

用户提交已有 idea，系统进行多维度评审：

```
memory_retriever → inject_input_ideas
→ [novelty_critic, feasibility_critic]  (并行 fan-out)
→ judge                                 (fan-in)
→ novelty_checker → END
```

---

## 12.7 下一步路线图

### 已完成

- ~~Phase 6：记忆系统~~ ✅
- ~~Phase 7：多工作流支持~~ ✅
- ~~Phase 8：高级 Agent 角色~~ ✅
- ~~Phase 9：向量检索 + 语义记忆~~ ✅

### 未来方向

- **Workflow Router 自动选路**：根据用户意图自动推荐工作流（当前需手动选择）
- **更多工作流**：Method Composition、Novelty Exploration、Benchmark、Experiment Compression
- **Proposal Writer Agent**：自动生成研究提案草稿
- **Gap 图谱可视化**：Neo4j + 关系图展示 gap 发现
- **多用户支持 + 权限管理**
- **GPU 资源管理**：支持 Pilot 实验自动执行
