from datetime import datetime

from pydantic import BaseModel


class ProjectCreate(BaseModel):
    name: str
    description: str | None = None
    topic: str | None = None
    constraints: dict | None = None
    preferences: dict | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    topic: str | None = None
    constraints: dict | None = None
    preferences: dict | None = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str | None = None
    topic: str | None = None
    constraints: dict | None = None
    preferences: dict | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
