"""
Structured Card schemas used by all Agents as intermediate objects.

Based on PRD Section 13 and Agent工作流 Section 4.2:
- PaperCard: 论文结构化摘要
- MechanismCard: 方法模块
- EvidenceCard: 最小证据单元
- GapCard: 研究空白
- IdeaCard: 候选科研方向
- CriticResult: 结构化评审
- ExperimentPlan: 最小实验路线
- ProposalDraft: 研究提案
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


# --- Enums ---

class GapType(str, Enum):
    unsolved_problem = "unsolved_problem"
    method_conflict = "method_conflict"
    experiment_gap = "experiment_gap"
    combination_opportunity = "combination_opportunity"
    scale_limitation = "scale_limitation"


class IdeaType(str, Enum):
    conservative = "conservative"
    novel = "novel"
    combination = "combination"
    ablation = "ablation"
    scaling = "scaling"


class CriticDimension(str, Enum):
    novelty = "novelty"
    evidence = "evidence"
    feasibility = "feasibility"
    experiment = "experiment"


class CriticVerdict(str, Enum):
    pass_ = "pass"
    revise = "revise"
    veto = "veto"


class EvidenceRole(str, Enum):
    supporting = "supporting"
    limitation = "limitation"
    failure = "failure"
    neutral = "neutral"


# --- Card Schemas ---

class PaperCard(BaseModel):
    """论文结构化摘要：研究问题、方法、贡献、数据集、指标、limitation"""
    paper_id: str
    title: str
    research_problem: str = Field(description="论文要解决的核心问题")
    method_summary: str = Field(description="方法概述")
    contributions: list[str] = Field(default_factory=list, description="主要贡献")
    datasets: list[str] = Field(default_factory=list, description="使用的数据集")
    metrics: list[str] = Field(default_factory=list, description="评估指标")
    limitations: list[str] = Field(default_factory=list, description="论文自述的limitation")
    keywords: list[str] = Field(default_factory=list)


class MechanismCard(BaseModel):
    """方法模块卡片：模块名、阶段、输入输出、关系、可替换性"""
    paper_id: str
    module_name: str = Field(description="模块/组件名称")
    stage: str = Field(description="所属阶段: preprocessing/encoding/decoding/loss/inference")
    inputs: list[str] = Field(default_factory=list, description="输入数据/表示")
    outputs: list[str] = Field(default_factory=list, description="输出数据/表示")
    description: str = Field(description="模块功能描述")
    dependencies: list[str] = Field(default_factory=list, description="依赖的其他模块")
    replaceable: bool = Field(default=False, description="是否可替换")
    replacement_candidates: list[str] = Field(default_factory=list, description="可替换为什么")


class EvidenceCard(BaseModel):
    """最小证据单元：内容、角色、来源页码、图表引用"""
    paper_id: str
    content: str = Field(description="证据内容摘要")
    evidence_type: str = Field(description="result/figure/table/claim/ablation/failure")
    role: EvidenceRole = Field(description="证据角色")
    source_section: str | None = Field(default=None, description="来源章节")
    source_page: int | None = Field(default=None, description="来源页码")
    figure_ref: str | None = Field(default=None, description="图表引用, e.g. Figure 3, Table 2")
    strength: str = Field(default="moderate", description="strong/moderate/weak")


class GapCard(BaseModel):
    """研究空白：未解决问题、方法冲突、实验缺口、组合机会"""
    gap_type: GapType = Field(description="空白类型")
    description: str = Field(description="空白描述")
    source_paper_ids: list[str] = Field(default_factory=list, description="来源论文")
    related_mechanisms: list[str] = Field(default_factory=list, description="相关方法模块")
    importance: str = Field(default="medium", description="high/medium/low")
    evidence_support: list[str] = Field(default_factory=list, description="支撑该gap的证据摘要")


class IdeaCard(BaseModel):
    """候选科研方向：问题、假设、技术路线、证据、风险、类型标签"""
    title: str
    idea_type: IdeaType = Field(description="idea类型")
    problem_statement: str = Field(description="要解决的问题")
    hypothesis: str = Field(description="核心假设")
    proposed_method: str = Field(description="技术路线概述")
    novelty_claim: str = Field(description="新颖性声明")
    evidence_refs: list[str] = Field(default_factory=list, description="支撑证据引用")
    source_gaps: list[str] = Field(default_factory=list, description="来源gap描述")
    risks: list[str] = Field(default_factory=list, description="风险与挑战")
    estimated_effort: str | None = Field(default=None, description="预估工作量: low/medium/high")


class CriticResult(BaseModel):
    """结构化评审结果"""
    idea_title: str
    dimension: CriticDimension = Field(description="评审维度")
    verdict: CriticVerdict = Field(description="pass/revise/veto")
    score: float = Field(ge=0, le=10, description="评分 0-10")
    reasoning: str = Field(description="评审理由")
    suggestions: list[str] = Field(default_factory=list, description="修改建议")
    can_revise: bool = Field(default=True, description="是否可修订")


class ExperimentPlanCard(BaseModel):
    """最小实验计划"""
    idea_title: str
    baselines: list[str] = Field(default_factory=list, description="baseline方法")
    datasets: list[str] = Field(default_factory=list, description="数据集")
    metrics: list[str] = Field(default_factory=list, description="评估指标")
    ablation_items: list[str] = Field(default_factory=list, description="消融实验项")
    steps: list[str] = Field(default_factory=list, description="实验步骤")
    expected_outcomes: str = Field(default="", description="预期结果")
    timeline: str | None = Field(default=None, description="时间线估计")
    fallback_plan: str | None = Field(default=None, description="备选方案")
    compute_requirements: str | None = Field(default=None, description="计算资源需求")


class ProposalDraft(BaseModel):
    """研究提案草稿"""
    title: str
    problem_statement: str
    motivation: str
    proposed_method: str
    contributions: list[str] = Field(default_factory=list)
    experiment_plan: str = Field(default="")
    risks_and_mitigations: list[str] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)


# --- Workflow control schemas ---

class TaskSpec(BaseModel):
    """任务规格"""
    project_id: str
    instruction: str = Field(description="用户说明/研究方向")
    constraints: dict = Field(default_factory=dict, description="约束条件")
    preferences: dict = Field(default_factory=dict, description="偏好设置")


class WorkflowPlan(BaseModel):
    """工作流计划"""
    workflow_type: str = Field(description="工作流类型")
    enabled_agents: list[str] = Field(default_factory=list, description="启用的Agent列表")
    max_iterations: int = Field(default=2, description="最大迭代轮次")
    max_ideas: int = Field(default=10, description="最大候选idea数")
    enable_revision: bool = Field(default=True, description="是否启用修订")


# --- Memory schema ---

class MemoryEntry(BaseModel):
    """记忆条目"""
    memory_type: str = Field(description="paper/idea/critic/dead_end/preference/project")
    project_id: str
    content: dict = Field(description="记忆内容")
    source: str | None = Field(default=None, description="来源说明")
    source_id: str | None = Field(default=None, description="来源对象ID")
