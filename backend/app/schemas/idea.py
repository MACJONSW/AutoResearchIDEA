from datetime import datetime

from pydantic import BaseModel


class IdeaListResponse(BaseModel):
    id: str
    project_id: str
    run_id: str | None = None
    title: str
    problem_statement: str | None = None
    proposed_method: str | None = None
    feasibility_score: float | None = None
    risk_level: str | None = None
    contribution_type: str | None = None
    novelty_score: float | None = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CriticResultResponse(BaseModel):
    id: str
    dimension: str
    verdict: str
    score: float | None = None
    reasoning: str | None = None
    suggestions: list = []

    model_config = {"from_attributes": True}


class ExperimentPlanResponse(BaseModel):
    id: str
    baselines: list = []
    datasets: list = []
    metrics: list = []
    ablation_items: list = []
    steps: list = []
    expected_outcomes: str | None = None

    model_config = {"from_attributes": True}


class IdeaResponse(BaseModel):
    id: str
    project_id: str
    run_id: str | None = None
    title: str
    problem_statement: str | None = None
    proposed_method: str | None = None
    novelty_analysis: str | None = None
    feasibility_score: float | None = None
    evidence_refs: dict | None = None
    risk_level: str | None = None
    contribution_type: str | None = None
    novelty_score: float | None = None
    reviewer_objection: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class NoveltyResultResponse(BaseModel):
    id: str
    novelty_score: float
    closest_work: str
    differentiation: str
    recommendation: str
    positioning: str

    model_config = {"from_attributes": True}


class IdeaDetailResponse(IdeaResponse):
    """Full idea detail including critic results, experiment plans, and novelty results."""
    critic_results: list[CriticResultResponse] = []
    experiment_plans: list[ExperimentPlanResponse] = []
    novelty_results: list[NoveltyResultResponse] = []


class IdeaStatusUpdate(BaseModel):
    status: str
