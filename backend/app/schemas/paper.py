from datetime import datetime

from pydantic import BaseModel


class PaperListResponse(BaseModel):
    id: str
    project_id: str
    title: str
    authors: str | None = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PaperResponse(BaseModel):
    id: str
    project_id: str
    title: str
    authors: str | None = None
    abstract: str | None = None
    file_path: str
    file_hash: str | None = None
    parsed_content: dict | None = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
