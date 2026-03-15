from typing import Annotated, TypedDict
from operator import add


class MethodInfo(TypedDict):
    paper_id: str
    method_name: str
    description: str
    key_steps: list[str]
    assumptions: list[str]
    limitations: list[str]


class EvidenceInfo(TypedDict):
    paper_id: str
    evidence_type: str  # result, figure, table, claim
    description: str
    strength: str  # strong, moderate, weak
    limitations: list[str]


class GapInfo(TypedDict):
    gap_id: str
    description: str
    source_papers: list[str]
    gap_type: str  # methodological, empirical, theoretical
    importance: str  # high, medium, low
    related_methods: list[str]


class RawIdea(TypedDict):
    idea_id: str
    title: str
    problem_statement: str
    proposed_method: str
    novelty_analysis: str
    related_gaps: list[str]
    inspiration_sources: list[str]
    contribution_type: str  # empirical, method, theory, diagnostic
    risk_level: str  # low, medium, high
    estimated_effort: str  # days, weeks, months


class CritiquedIdea(TypedDict):
    idea_id: str
    title: str
    problem_statement: str
    proposed_method: str
    novelty_analysis: str
    feasibility_score: float
    critique: str
    verdict: str  # pass, revise, reject
    suggestions: list[str]
    reviewer_objection: str  # strongest likely reviewer objection
    contribution_type: str  # empirical, method, theory, diagnostic
    risk_level: str  # low, medium, high


class ExperimentPlan(TypedDict):
    idea_id: str
    title: str
    datasets: list[str]
    baselines: list[str]
    metrics: list[str]
    steps: list[str]
    expected_outcomes: str
    estimated_effort: str


class LandscapeMap(TypedDict):
    sub_directions: list[dict]  # [{name, papers, summary}]
    gaps_identified: list[str]
    open_problems: list[str]
    key_terms: list[str]
    arxiv_papers: list[dict]  # raw arXiv search results


class NoveltyResult(TypedDict):
    idea_id: str
    novelty_score: float  # 0-10
    closest_work: str  # title/description of closest prior work
    differentiation: str  # what makes this idea different
    recommendation: str  # proceed, proceed_with_caution, abandon
    positioning: str  # suggested framing for novelty


class LimitationInfo(TypedDict):
    paper_id: str
    limitation: str
    context: str  # section where found (discussion, conclusion, etc.)
    severity: str  # major, minor


class EvaluationInfo(TypedDict):
    paper_id: str
    datasets: list[str]
    metrics: list[str]
    baselines: list[str]
    main_results: str


class JudgeVerdict(TypedDict):
    idea_id: str
    rank: int
    final_verdict: str  # pass, revise, reject
    aggregated_score: float
    reasoning: str
    critic_summaries: list[dict]  # [{dimension, verdict, score}]


class IdeaGenerationState(TypedDict):
    project_id: str
    run_id: str
    paper_ids: list[str]
    parsed_papers: list[dict]
    landscape_map: LandscapeMap
    retrieved_memories: list[dict]  # memories from previous runs
    methods: Annotated[list[MethodInfo], add]
    evidence: Annotated[list[EvidenceInfo], add]
    limitations: Annotated[list[LimitationInfo], add]
    evaluations: Annotated[list[EvaluationInfo], add]
    gaps: Annotated[list[GapInfo], add]
    raw_ideas: list[RawIdea]  # replaced each iteration
    conservative_ideas: list[RawIdea]  # from conservative generator
    novel_ideas: list[RawIdea]  # from novel generator
    critiqued_ideas: list[CritiquedIdea]  # replaced each iteration
    judge_verdicts: list[JudgeVerdict]
    revised_ideas: list[RawIdea]  # from revision agent
    novelty_results: Annotated[list[NoveltyResult], add]
    experiment_plans: Annotated[list[ExperimentPlan], add]
    iteration_count: int
    max_iterations: int
    current_step: str
    errors: Annotated[list[str], add]
