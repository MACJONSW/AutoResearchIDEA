"""Vector search API — semantic similarity search across papers, ideas, and memories."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.embedding_service import embedding_service

router = APIRouter()


class SearchResult(BaseModel):
    id: str
    text_preview: str
    similarity: float
    type: str  # paper, idea, memory
    memory_type: str | None = None


class SearchRequest(BaseModel):
    query: str
    types: list[str] = ["paper", "idea", "memory"]
    limit: int = 10


@router.post("/search/semantic", response_model=list[SearchResult])
async def semantic_search(
    data: SearchRequest,
    db: AsyncSession = Depends(get_db),
):
    """Search across papers, ideas, and memories using semantic similarity."""
    results: list[SearchResult] = []
    per_type_limit = max(1, data.limit // len(data.types)) if data.types else data.limit

    if "paper" in data.types:
        papers = await embedding_service.search_similar_papers(
            db, data.query, limit=per_type_limit
        )
        results.extend(
            SearchResult(
                id=p["paper_id"], text_preview=p["text_preview"],
                similarity=p["similarity"], type="paper",
            )
            for p in papers
        )

    if "idea" in data.types:
        ideas = await embedding_service.search_similar_ideas(
            db, data.query, limit=per_type_limit
        )
        results.extend(
            SearchResult(
                id=i["idea_id"], text_preview=i["text_preview"],
                similarity=i["similarity"], type="idea",
            )
            for i in ideas
        )

    if "memory" in data.types:
        memories = await embedding_service.search_similar_memories(
            db, data.query, limit=per_type_limit
        )
        results.extend(
            SearchResult(
                id=m["memory_id"], text_preview=m["text_preview"],
                similarity=m["similarity"], type="memory",
                memory_type=m.get("memory_type"),
            )
            for m in memories
        )

    # Sort by similarity descending and limit
    results.sort(key=lambda r: r.similarity, reverse=True)
    return results[:data.limit]


@router.post("/papers/{paper_id}/embed")
async def embed_paper(paper_id: str, db: AsyncSession = Depends(get_db)):
    """Manually trigger embedding generation for a paper."""
    from app.models.paper import Paper
    paper = await db.get(Paper, paper_id)
    if not paper:
        from fastapi import HTTPException
        raise HTTPException(404, "Paper not found")
    content = (paper.parsed_content or {}).get("full_text", "")
    await embedding_service.embed_paper(db, paper_id, paper.title, content)
    await db.commit()
    return {"status": "embedded", "paper_id": paper_id}


@router.post("/ideas/{idea_id}/embed")
async def embed_idea(idea_id: str, db: AsyncSession = Depends(get_db)):
    """Manually trigger embedding generation for an idea."""
    from app.models.idea import Idea
    idea = await db.get(Idea, idea_id)
    if not idea:
        from fastapi import HTTPException
        raise HTTPException(404, "Idea not found")
    await embedding_service.embed_idea(
        db, idea_id, idea.title,
        idea.problem_statement or "", idea.proposed_method or "",
    )
    await db.commit()
    return {"status": "embedded", "idea_id": idea_id}
