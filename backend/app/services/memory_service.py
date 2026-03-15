"""Memory service for cross-run knowledge accumulation."""

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.memory import Memory

logger = logging.getLogger(__name__)


class MemoryService:
    async def create_memory(
        self,
        db: AsyncSession,
        project_id: str,
        memory_type: str,
        content: dict,
        source: str | None = None,
        source_id: str | None = None,
    ) -> Memory:
        memory = Memory(
            project_id=project_id,
            memory_type=memory_type,
            content=content,
            source=source,
            source_id=source_id,
        )
        db.add(memory)
        await db.commit()
        await db.refresh(memory)
        return memory

    async def list_memories(
        self,
        db: AsyncSession,
        project_id: str,
        memory_type: str | None = None,
        limit: int = 50,
    ) -> list[Memory]:
        stmt = select(Memory).where(Memory.project_id == project_id)
        if memory_type:
            stmt = stmt.where(Memory.memory_type == memory_type)
        stmt = stmt.order_by(Memory.created_at.desc()).limit(limit)
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_memory(self, db: AsyncSession, memory_id: str) -> Memory | None:
        return await db.get(Memory, memory_id)

    async def delete_memory(self, db: AsyncSession, memory_id: str) -> bool:
        memory = await db.get(Memory, memory_id)
        if not memory:
            return False
        await db.delete(memory)
        await db.commit()
        return True

    async def search_memories(
        self,
        db: AsyncSession,
        project_id: str,
        memory_types: list[str],
        limit: int = 20,
    ) -> list[Memory]:
        """Retrieve relevant memories by types, ordered by recency."""
        stmt = (
            select(Memory)
            .where(Memory.project_id == project_id)
            .where(Memory.memory_type.in_(memory_types))
            .order_by(Memory.created_at.desc())
            .limit(limit)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def write_run_memories(
        self,
        db: AsyncSession,
        project_id: str,
        run_id: str,
        final_state: dict,
    ) -> list[Memory]:
        """Extract and persist memories from a completed workflow run."""
        memories = []

        # Idea memories: store successful ideas for pattern recognition
        for idea in final_state.get("critiqued_ideas", []):
            if idea.get("verdict") == "pass":
                mem = Memory(
                    project_id=project_id,
                    memory_type="idea",
                    content={
                        "title": idea.get("title", ""),
                        "problem_statement": idea.get("problem_statement", ""),
                        "proposed_method": idea.get("proposed_method", ""),
                        "feasibility_score": idea.get("feasibility_score"),
                        "contribution_type": idea.get("contribution_type", ""),
                    },
                    source=f"run:{run_id}",
                    source_id=idea.get("idea_id"),
                )
                db.add(mem)
                memories.append(mem)

        # Dead-end memories: store rejected ideas to avoid regeneration
        for idea in final_state.get("critiqued_ideas", []):
            if idea.get("verdict") == "reject":
                mem = Memory(
                    project_id=project_id,
                    memory_type="dead_end",
                    content={
                        "title": idea.get("title", ""),
                        "reason": idea.get("critique", ""),
                        "problem_statement": idea.get("problem_statement", ""),
                    },
                    source=f"run:{run_id}",
                    source_id=idea.get("idea_id"),
                )
                db.add(mem)
                memories.append(mem)

        # Critic memory: aggregate common feedback patterns
        critiques = final_state.get("critiqued_ideas", [])
        if critiques:
            common_weaknesses = []
            for idea in critiques:
                if idea.get("verdict") in ("reject", "revise"):
                    critique_text = idea.get("critique", "")
                    if critique_text:
                        common_weaknesses.append(critique_text[:200])

            if common_weaknesses:
                mem = Memory(
                    project_id=project_id,
                    memory_type="critic",
                    content={
                        "common_weaknesses": common_weaknesses[:10],
                        "pass_count": sum(
                            1 for i in critiques if i.get("verdict") == "pass"
                        ),
                        "reject_count": sum(
                            1 for i in critiques if i.get("verdict") == "reject"
                        ),
                        "revise_count": sum(
                            1 for i in critiques if i.get("verdict") == "revise"
                        ),
                    },
                    source=f"run:{run_id}",
                )
                db.add(mem)
                memories.append(mem)

        if memories:
            await db.commit()
            logger.info(
                "Wrote %d memories for project %s from run %s",
                len(memories), project_id, run_id,
            )

        return memories


memory_service = MemoryService()
