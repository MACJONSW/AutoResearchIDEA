from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.idea import Idea
from app.models.paper import Paper
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectUpdate


class ProjectService:
    async def create(self, db: AsyncSession, data: ProjectCreate) -> Project:
        project = Project(**data.model_dump())
        db.add(project)
        await db.commit()
        await db.refresh(project)
        return project

    async def list_all(self, db: AsyncSession) -> list[dict]:
        stmt = (
            select(
                Project,
                func.count(Paper.id.distinct()).label("paper_count"),
                func.count(Idea.id.distinct()).label("idea_count"),
            )
            .outerjoin(Paper, Paper.project_id == Project.id)
            .outerjoin(Idea, Idea.project_id == Project.id)
            .group_by(Project.id)
            .order_by(Project.updated_at.desc())
        )
        result = await db.execute(stmt)
        rows = result.all()
        return [
            {
                **row[0].__dict__,
                "paper_count": row[1],
                "idea_count": row[2],
            }
            for row in rows
        ]

    async def get(self, db: AsyncSession, project_id: str) -> Project | None:
        return await db.get(Project, project_id)

    async def update(self, db: AsyncSession, project_id: str, data: ProjectUpdate) -> Project | None:
        project = await db.get(Project, project_id)
        if not project:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(project, key, value)
        await db.commit()
        await db.refresh(project)
        return project

    async def delete(self, db: AsyncSession, project_id: str) -> bool:
        project = await db.get(Project, project_id)
        if not project:
            return False
        await db.delete(project)
        await db.commit()
        return True


project_service = ProjectService()
