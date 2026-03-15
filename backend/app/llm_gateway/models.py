from dataclasses import dataclass, field
from enum import Enum


class ProviderType(str, Enum):
    OPENAI = "openai"
    GEMINI = "gemini"
    ANTHROPIC = "anthropic"
    OPENAI_COMPATIBLE = "openai_compatible"


class ModelCapability(str, Enum):
    TEXT = "text"
    VISION = "vision"
    STRUCTURED_OUTPUT = "structured_output"
    EMBEDDINGS = "embeddings"
    DOCUMENT_INPUT = "document_input"
    TOOLS = "tools"
    FILE_SEARCH = "file_search"


@dataclass
class ProviderConfig:
    provider_id: str
    provider_type: ProviderType
    api_key: str
    base_url: str | None = None
    api_version: str | None = None
    extra_headers: dict | None = None
    timeout_sec: int = 120
    max_retries: int = 2
    enabled: bool = True


@dataclass
class EndpointConfig:
    endpoint_id: str
    provider_id: str
    model_name: str
    capabilities: list[ModelCapability] = field(default_factory=list)
    rpm_limit: int | None = None
    tpm_limit: int | None = None
    cost_per_input_token: float | None = None
    cost_per_output_token: float | None = None
    priority: int = 1
    enabled: bool = True


@dataclass
class AgentBinding:
    agent_name: str
    primary_endpoint_id: str
    secondary_endpoint_ids: list[str] = field(default_factory=list)
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout_sec: int = 120


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    cost: float = 0.0
