from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.idea import IdeaStatus
from app.schemas.idea import IdeaDetailResponse, IdeaListResponse, IdeaResponse, IdeaStatusUpdate, NoveltyResultResponse
from app.services.idea_service import idea_service

router = APIRouter()


@router.get("/projects/{project_id}/ideas", response_model=list[IdeaListResponse])
async def list_ideas(project_id: str, db: AsyncSession = Depends(get_db)):
    return await idea_service.list_ideas(db, project_id)


@router.get("/ideas/{idea_id}", response_model=IdeaDetailResponse)
async def get_idea(idea_id: str, db: AsyncSession = Depends(get_db)):
    detail = await idea_service.get_idea_detail(db, idea_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Idea not found")
    idea = detail["idea"]
    return IdeaDetailResponse(
        id=idea.id,
        project_id=idea.project_id,
        run_id=idea.run_id,
        title=idea.title,
        problem_statement=idea.problem_statement,
        proposed_method=idea.proposed_method,
        novelty_analysis=idea.novelty_analysis,
        feasibility_score=idea.feasibility_score,
        evidence_refs=idea.evidence_refs,
        risk_level=idea.risk_level,
        contribution_type=idea.contribution_type,
        novelty_score=idea.novelty_score,
        reviewer_objection=idea.reviewer_objection,
        status=idea.status.value if hasattr(idea.status, "value") else idea.status,
        created_at=idea.created_at,
        updated_at=idea.updated_at,
        critic_results=detail["critic_results"],
        experiment_plans=detail["experiment_plans"],
        novelty_results=detail["novelty_results"],
    )


@router.patch("/ideas/{idea_id}", response_model=IdeaResponse)
async def update_idea_status(
    idea_id: str, data: IdeaStatusUpdate, db: AsyncSession = Depends(get_db)
):
    idea = await idea_service.update_idea_status(db, idea_id, data.status)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    return idea
