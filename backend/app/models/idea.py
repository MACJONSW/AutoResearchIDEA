import enum

from sqlalchemy import Enum, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models import Base, TimestampMixin, UUIDMixin


class IdeaStatus(str, enum.Enum):
    draft = "draft"
    reviewed = "reviewed"
    accepted = "accepted"
    rejected = "rejected"
    archived = "archived"


class Idea(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "ideas"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("runs.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    problem_statement: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_method: Mapped[str | None] = mapped_column(Text, nullable=True)
    novelty_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    feasibility_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_refs: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[IdeaStatus] = mapped_column(
        Enum(IdeaStatus), default=IdeaStatus.draft, nullable=False
    )

    project = relationship("Project", back_populates="ideas")
    run = relationship("Run", back_populates="ideas")
