"""Memory CRUD API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.memory import MemoryCreate, MemoryResponse
from app.services.memory_service import memory_service

router = APIRouter()


@router.get("/projects/{project_id}/memories", response_model=list[MemoryResponse])
async def list_memories(
    project_id: str,
    type: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await memory_service.list_memories(db, project_id, memory_type=type)


@router.get("/memories/{memory_id}", response_model=MemoryResponse)
async def get_memory(memory_id: str, db: AsyncSession = Depends(get_db)):
    memory = await memory_service.get_memory(db, memory_id)
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    return memory


@router.post("/projects/{project_id}/memories", response_model=MemoryResponse, status_code=201)
async def create_memory(
    project_id: str,
    data: MemoryCreate,
    db: AsyncSession = Depends(get_db),
):
    return await memory_service.create_memory(
        db,
        project_id=project_id,
        memory_type=data.memory_type,
        content=data.content,
        source=data.source,
        source_id=data.source_id,
    )


@router.delete("/memories/{memory_id}", status_code=204)
async def delete_memory(memory_id: str, db: AsyncSession = Depends(get_db)):
    deleted = await memory_service.delete_memory(db, memory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Memory not found")
