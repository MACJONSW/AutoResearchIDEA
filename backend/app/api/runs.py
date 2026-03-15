from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.llm import RunCreate, RunResponse
from app.services.idea_service import idea_service

router = APIRouter()


@router.post("/projects/{project_id}/runs", response_model=RunResponse, status_code=201)
async def start_run(
    project_id: str, data: RunCreate, db: AsyncSession = Depends(get_db)
):
    run = await idea_service.start_run(db, project_id, data.paper_ids, data.config)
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
