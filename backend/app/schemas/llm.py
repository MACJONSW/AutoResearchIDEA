from datetime import datetime

from pydantic import BaseModel


# --- Run schemas ---

class RunCreate(BaseModel):
    paper_ids: list[str]
    workflow_type: str = "fast_scan"
    config: dict | None = None
    input_ideas: list[dict] | None = None  # for idea_review workflow


class RunResponse(BaseModel):
    id: str
    project_id: str
    paper_ids: list
    workflow_type: str
    status: str
    config: dict | None = None
    result_summary: dict | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Provider schemas ---

class ProviderCreate(BaseModel):
    provider_id: str
    provider_type: str
    base_url: str | None = None
    api_key: str | None = None
    api_version: str | None = None
    extra_headers: dict | None = None
    enabled: bool = True


class ProviderResponse(BaseModel):
    id: str
    provider_id: str
    provider_type: str
    base_url: str | None = None
    api_version: str | None = None
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Endpoint schemas ---

class EndpointCreate(BaseModel):
    endpoint_id: str
    provider_id: str
    model_name: str
    capabilities: list[str] = []
    rpm_limit: int | None = None
    tpm_limit: int | None = None
    cost_profile: dict | None = None
    priority: int = 1
    enabled: bool = True


class EndpointResponse(BaseModel):
    id: str
    endpoint_id: str
    provider_id: str
    model_name: str
    capabilities: list
    rpm_limit: int | None = None
    tpm_limit: int | None = None
    cost_profile: dict | None = None
    priority: int
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Agent binding schemas ---

class AgentBindingCreate(BaseModel):
    agent_name: str
    primary_endpoint_id: str
    secondary_endpoint_ids: list[str] = []
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout_sec: int = 120


class AgentBindingResponse(BaseModel):
    id: str
    agent_name: str
    primary_endpoint_id: str
    secondary_endpoint_ids: list
    temperature: float
    max_tokens: int
    timeout_sec: int
    created_at: datetime

    model_config = {"from_attributes": True}
