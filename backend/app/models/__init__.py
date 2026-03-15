import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )


class UUIDMixin:
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )


from app.models.project import Project  # noqa: E402, F401
from app.models.paper import Paper, PaperStatus  # noqa: E402, F401
from app.models.idea import Idea, IdeaStatus  # noqa: E402, F401
from app.models.run import Run, RunStatus  # noqa: E402, F401
from app.models.llm_config import LLMProvider, LLMEndpoint, AgentModelBinding, LLMCallLog  # noqa: E402, F401
from app.models.cards import (  # noqa: E402, F401
    PaperCardModel, MechanismCardModel, EvidenceCardModel,
    GapCardModel, CriticResultModel, ExperimentPlanModel,
    NoveltyResultModel,
)
from app.models.memory import Memory  # noqa: E402, F401
from app.models.embedding import PaperEmbedding, IdeaEmbedding, MemoryEmbedding  # noqa: E402, F401
