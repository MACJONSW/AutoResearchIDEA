"""Pydantic schemas for Memory CRUD operations."""

from datetime import datetime

from pydantic import BaseModel, Field


class MemoryCreate(BaseModel):
    memory_type: str = Field(description="paper/idea/critic/dead_end/preference/project")
    content: dict = Field(description="Structured memory content")
    source: str | None = Field(default=None, description="Origin description")
    source_id: str | None = Field(default=None, description="Source entity ID")


class MemoryResponse(BaseModel):
    id: str
    memory_type: str
    project_id: str
    content: dict
    source: str | None = None
    source_id: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
