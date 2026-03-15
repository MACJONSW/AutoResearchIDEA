from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.paper import PaperListResponse, PaperResponse
from app.services.paper_service import paper_service

router = APIRouter()


@router.post("/projects/{project_id}/papers", response_model=PaperResponse, status_code=201)
async def upload_paper(
    project_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")
    return await paper_service.upload(db, project_id, file)


@router.get("/projects/{project_id}/papers", response_model=list[PaperListResponse])
async def list_papers(project_id: str, db: AsyncSession = Depends(get_db)):
    return await paper_service.list_by_project(db, project_id)


@router.get("/papers/{paper_id}", response_model=PaperResponse)
async def get_paper(paper_id: str, db: AsyncSession = Depends(get_db)):
    paper = await paper_service.get(db, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@router.delete("/papers/{paper_id}", status_code=204)
async def delete_paper(paper_id: str, db: AsyncSession = Depends(get_db)):
    if not await paper_service.delete(db, paper_id):
        raise HTTPException(status_code=404, detail="Paper not found")


@router.post("/papers/{paper_id}/parse", response_model=PaperResponse)
async def parse_paper(paper_id: str, db: AsyncSession = Depends(get_db)):
    """Trigger PDF parsing for a paper."""
    from app.doc_processing.parser import doc_parser
    from app.models.paper import PaperStatus

    paper = await paper_service.get(db, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    paper.status = PaperStatus.parsing
    await db.commit()

    try:
        parsed = await doc_parser.parse(paper.file_path)
        paper = await paper_service.update_parsed(
            db,
            paper_id,
            parsed_content=parsed,
            title=parsed.get("title"),
            authors=parsed.get("authors"),
            abstract=parsed.get("abstract"),
        )

        # Generate embedding for the parsed paper (best-effort)
        try:
            from app.services.embedding_service import embedding_service
            content = parsed.get("full_text", "")
            await embedding_service.embed_paper(db, paper_id, paper.title, content)
            await db.commit()
        except Exception:
            pass  # Non-fatal — embedding can be generated later

        return paper
    except Exception as e:
        paper.status = PaperStatus.failed
        await db.commit()
        raise HTTPException(status_code=500, detail=f"Parsing failed: {str(e)}")
