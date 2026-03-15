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


class ExperimentPlan(TypedDict):
    idea_id: str
    title: str
    datasets: list[str]
    baselines: list[str]
    metrics: list[str]
    steps: list[str]
    expected_outcomes: str
    estimated_effort: str


class IdeaGenerationState(TypedDict):
    project_id: str
    run_id: str
    paper_ids: list[str]
    parsed_papers: list[dict]
    methods: Annotated[list[MethodInfo], add]
    evidence: Annotated[list[EvidenceInfo], add]
    gaps: Annotated[list[GapInfo], add]
    raw_ideas: list[RawIdea]  # replaced each iteration
    critiqued_ideas: list[CritiquedIdea]  # replaced each iteration
    experiment_plans: Annotated[list[ExperimentPlan], add]
    iteration_count: int
    max_iterations: int
    current_step: str
    errors: Annotated[list[str], add]
