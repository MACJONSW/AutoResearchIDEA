from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.llm import RunCreate, RunResponse
from app.services.idea_service import idea_service

router = APIRouter()


class WorkflowInfoResponse(BaseModel):
    workflow_type: str
    name: str
    description: str
    node_count: int
    estimated_minutes: int


@router.get("/workflows", response_model=list[WorkflowInfoResponse])
async def list_workflows():
    from app.agents.workflows import list_workflows as _list_workflows
    return [
        WorkflowInfoResponse(
            workflow_type=w.workflow_type,
            name=w.name,
            description=w.description,
            node_count=w.node_count,
            estimated_minutes=w.estimated_minutes,
        )
        for w in _list_workflows()
    ]


@router.post("/projects/{project_id}/runs", response_model=RunResponse, status_code=201)
async def start_run(
    project_id: str, data: RunCreate, db: AsyncSession = Depends(get_db)
):
    config = data.config or {}
    config["workflow_type"] = data.workflow_type
    if data.input_ideas:
        config["input_ideas"] = data.input_ideas
    run = await idea_service.start_run(db, project_id, data.paper_ids, config)
    return run


@router.get("/projects/{project_id}/runs", response_model=list[RunResponse])
async def list_runs(project_id: str, db: AsyncSession = Depends(get_db)):
    return await idea_service.list_runs(db, project_id)


@router.get("/runs/{run_id}", response_model=RunResponse)
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)):
    run = await idea_service.get_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run
