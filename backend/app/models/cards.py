"""Card ORM models: paper_cards, mechanism_cards, evidence_cards, gap_cards, critic_results, experiment_plans"""

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base, TimestampMixin, UUIDMixin


class PaperCardModel(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "paper_cards"

    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    research_problem: Mapped[str] = mapped_column(Text, nullable=False)
    method_summary: Mapped[str] = mapped_column(Text, nullable=False)
    contributions: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    datasets: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    metrics: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    limitations: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    keywords: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)


class MechanismCardModel(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "mechanism_cards"

    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    module_name: Mapped[str] = mapped_column(String(300), nullable=False)
    stage: Mapped[str] = mapped_column(String(100), nullable=False)
    inputs: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    outputs: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    dependencies: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    replaceable: Mapped[bool] = mapped_column(default=False, nullable=False)
    replacement_candidates: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)


class EvidenceCardModel(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "evidence_cards"

    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(50), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    source_section: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    figure_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    strength: Mapped[str] = mapped_column(String(20), default="moderate", nullable=False)


class GapCardModel(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "gap_cards"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("runs.id", ondelete="SET NULL"), nullable=True
    )
    gap_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_paper_ids: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    related_mechanisms: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    importance: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    evidence_support: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)


class CriticResultModel(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "critic_results"

    idea_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ideas.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("runs.id", ondelete="SET NULL"), nullable=True
    )
    dimension: Mapped[str] = mapped_column(String(50), nullable=False)
    verdict: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    suggestions: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    can_revise: Mapped[bool] = mapped_column(default=True, nullable=False)


class ExperimentPlanModel(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "experiment_plans"

    idea_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ideas.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("runs.id", ondelete="SET NULL"), nullable=True
    )
    baselines: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    datasets: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    metrics: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    ablation_items: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    steps: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    expected_outcomes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    timeline: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fallback_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    compute_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)


class NoveltyResultModel(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "novelty_results"

    idea_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ideas.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("runs.id", ondelete="SET NULL"), nullable=True
    )
    novelty_score: Mapped[float] = mapped_column(Float, nullable=False)
    closest_work: Mapped[str] = mapped_column(Text, default="", nullable=False)
    differentiation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    recommendation: Mapped[str] = mapped_column(String(30), default="proceed_with_caution", nullable=False)
    positioning: Mapped[str] = mapped_column(Text, default="", nullable=False)
