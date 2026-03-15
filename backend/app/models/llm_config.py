from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base, TimestampMixin, UUIDMixin


class LLMProvider(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "llm_providers"

    provider_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    provider_type: Mapped[str] = mapped_column(String(50), nullable=False)  # openai, gemini, anthropic, openai_compatible
    base_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    api_key_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    api_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    extra_headers: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class LLMEndpoint(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "llm_endpoints"

    endpoint_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    provider_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("llm_providers.provider_id"), nullable=False
    )
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    capabilities: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    rpm_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tpm_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_profile: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AgentModelBinding(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "agent_model_bindings"

    agent_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    primary_endpoint_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("llm_endpoints.endpoint_id"), nullable=False
    )
    secondary_endpoint_ids: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    temperature: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    max_tokens: Mapped[int] = mapped_column(Integer, default=4096, nullable=False)
    timeout_sec: Mapped[int] = mapped_column(Integer, default=120, nullable=False)


class LLMCallLog(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "llm_call_logs"

    run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    endpoint_id: Mapped[str] = mapped_column(String(100), nullable=False)
    provider_id: Mapped[str] = mapped_column(String(100), nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completion_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_type: Mapped[str | None] = mapped_column(String(200), nullable=True)
