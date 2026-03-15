import hashlib
import shutil
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.paper import Paper, PaperStatus


class PaperService:
    async def upload(
        self, db: AsyncSession, project_id: str, file: UploadFile
    ) -> Paper:
        # Save file
        file_name = file.filename or "untitled.pdf"
        dest = settings.papers_dir / f"{project_id}_{file_name}"
        with open(dest, "wb") as f:
            content = await file.read()
            f.write(content)

        file_hash = hashlib.sha256(content).hexdigest()

        paper = Paper(
            project_id=project_id,
            title=Path(file_name).stem,
            file_path=str(dest),
            file_hash=file_hash,
            status=PaperStatus.uploaded,
        )
        db.add(paper)
        await db.commit()
        await db.refresh(paper)
        return paper

    async def list_by_project(self, db: AsyncSession, project_id: str) -> list[Paper]:
        result = await db.execute(
            select(Paper)
            .where(Paper.project_id == project_id)
            .order_by(Paper.created_at.desc())
        )
        return list(result.scalars().all())

    async def get(self, db: AsyncSession, paper_id: str) -> Paper | None:
        return await db.get(Paper, paper_id)

    async def update_parsed(
        self,
        db: AsyncSession,
        paper_id: str,
        parsed_content: dict,
        title: str | None = None,
        authors: str | None = None,
        abstract: str | None = None,
    ) -> Paper | None:
        paper = await db.get(Paper, paper_id)
        if not paper:
            return None
        paper.parsed_content = parsed_content
        paper.status = PaperStatus.parsed
        if title:
            paper.title = title
        if authors:
            paper.authors = authors
        if abstract:
            paper.abstract = abstract
        await db.commit()
        await db.refresh(paper)

        # Generate embedding for parsed paper (best-effort)
        try:
            from app.services.embedding_service import embedding_service
            content = parsed_content.get("full_text", "")
            await embedding_service.embed_paper(db, paper_id, paper.title, content)
            await db.commit()
        except Exception:
            pass  # embedding is optional

        return paper

    async def delete(self, db: AsyncSession, paper_id: str) -> bool:
        paper = await db.get(Paper, paper_id)
        if not paper:
            return False
        # Remove file
        file_path = Path(paper.file_path)
        if file_path.exists():
            file_path.unlink()
        await db.delete(paper)
        await db.commit()
        return True


paper_service = PaperService()
