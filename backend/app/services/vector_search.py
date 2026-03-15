"""Vector Search Service — pgvector-powered similarity search via separate embedding tables."""

import logging
from typing import Literal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

TableName = Literal["papers", "ideas", "memories"]

# Mapping from logical table name to the embedding join config
_TABLE_CONFIG = {
    "papers": {
        "emb_table": "paper_embeddings",
        "fk": "paper_id",
        "main_table": "papers",
        "project_col": "project_id",
    },
    "ideas": {
        "emb_table": "idea_embeddings",
        "fk": "idea_id",
        "main_table": "ideas",
        "project_col": "project_id",
    },
    "memories": {
        "emb_table": "memory_embeddings",
        "fk": "memory_id",
        "main_table": "memories",
        "project_col": "project_id",
    },
}


class VectorSearchService:
    """Similarity search using pgvector cosine distance on separate embedding tables."""

    async def search_similar(
        self,
        db: AsyncSession,
        table: TableName,
        query_text: str,
        limit: int = 10,
        threshold: float = 0.3,
        project_id: str | None = None,
    ) -> list[dict]:
        """Search for similar rows by embedding cosine distance."""
        query_embedding = await embedding_service.embed_text(query_text, db=db)
        if not query_embedding:
            return []
        return await self._search_by_vector(
            db, table, query_embedding, limit, threshold, project_id
        )

    async def _search_by_vector(
        self,
        db: AsyncSession,
        table: TableName,
        embedding: list[float],
        limit: int = 10,
        threshold: float = 0.3,
        project_id: str | None = None,
    ) -> list[dict]:
        """Raw vector search using a join on the embedding table."""
        cfg = _TABLE_CONFIG[table]
        embedding_str = "[" + ",".join(str(v) for v in embedding) + "]"

        project_filter = ""
        if project_id:
            project_filter = f"AND m.{cfg['project_col']} = :project_id"

        sql = text(f"""
            SELECT e.{cfg['fk']} AS id, e.text_preview,
                   1 - (e.embedding <=> :embedding::vector) AS similarity
            FROM {cfg['emb_table']} e
            JOIN {cfg['main_table']} m ON m.id = e.{cfg['fk']}
            WHERE (e.embedding <=> :embedding::vector) < :threshold
            {project_filter}
            ORDER BY e.embedding <=> :embedding::vector
            LIMIT :limit
        """)

        params: dict = {
            "embedding": embedding_str,
            "threshold": threshold,
            "limit": limit,
        }
        if project_id:
            params["project_id"] = project_id

        result = await db.execute(sql, params)
        rows = result.fetchall()
        return [
            {"id": row[0], "text_preview": row[1], "similarity": round(float(row[2]), 4)}
            for row in rows
        ]

    async def search_similar_memories(
        self, db: AsyncSession, query_text: str,
        project_id: str | None = None, limit: int = 10,
    ) -> list[dict]:
        """Search memories by semantic similarity."""
        return await self.search_similar(
            db, "memories", query_text, limit=limit, project_id=project_id
        )

    async def search_similar_papers(
        self, db: AsyncSession, query_text: str,
        project_id: str | None = None, limit: int = 5,
    ) -> list[dict]:
        """Search papers by semantic similarity."""
        return await self.search_similar(
            db, "papers", query_text, limit=limit, project_id=project_id
        )

    async def find_similar_ideas(
        self, db: AsyncSession, idea_id: str,
        project_id: str | None = None, limit: int = 5,
    ) -> list[dict]:
        """Find ideas similar to a given idea by its existing embedding."""
        result = await db.execute(text(
            "SELECT embedding FROM idea_embeddings WHERE idea_id = :idea_id"
        ), {"idea_id": idea_id})
        row = result.fetchone()
        if not row or not row[0]:
            return []

        emb_str = str(row[0])
        embedding = [float(v) for v in emb_str.strip("[]").split(",")]
        embedding_str = "[" + ",".join(str(v) for v in embedding) + "]"

        project_filter = ""
        params: dict = {"embedding": embedding_str, "idea_id": idea_id, "limit": limit}
        if project_id:
            project_filter = "AND i.project_id = :project_id"
            params["project_id"] = project_id

        sql = text(f"""
            SELECT ie.idea_id AS id, ie.text_preview,
                   1 - (ie.embedding <=> :embedding::vector) AS similarity
            FROM idea_embeddings ie
            JOIN ideas i ON i.id = ie.idea_id
            WHERE ie.idea_id != :idea_id
            {project_filter}
            ORDER BY ie.embedding <=> :embedding::vector
            LIMIT :limit
        """)

        result = await db.execute(sql, params)
        rows = result.fetchall()
        return [
            {"id": row[0], "text_preview": row[1], "similarity": round(float(row[2]), 4)}
            for row in rows
        ]

    async def find_duplicate_ideas(
        self, db: AsyncSession, title: str, method: str,
        project_id: str, threshold: float = 0.15,
    ) -> list[dict]:
        """Check if a very similar idea already exists (for dedup)."""
        query_text = f"{title}. {method}"
        return await self.search_similar(
            db, "ideas", query_text, limit=3, threshold=threshold, project_id=project_id
        )


# Singleton
vector_search = VectorSearchService()
