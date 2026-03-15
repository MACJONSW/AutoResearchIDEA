"""Embedding Service — generates text embeddings via DashScope text-embedding-v3
and provides pgvector-based semantic search."""

import logging
from typing import Sequence

import httpx
from sqlalchemy import select, text as sa_text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.llm_config import LLMProvider

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "text-embedding-v3"
EMBEDDING_DIM = 1024


class EmbeddingService:
    """Generates embeddings using DashScope's OpenAI-compatible embedding API."""

    def __init__(self):
        self._api_key: str | None = None
        self._base_url: str | None = None
        self._initialized = False

    async def initialize(self, db: AsyncSession):
        """Load DashScope provider credentials from DB."""
        result = await db.execute(
            select(LLMProvider).where(LLMProvider.provider_id == "dashscope")
        )
        provider = result.scalar_one_or_none()
        if provider:
            self._api_key = provider.api_key_encrypted  # stored as plaintext currently
            self._base_url = provider.base_url
            self._initialized = True
            logger.info("EmbeddingService initialized (provider=dashscope)")
        else:
            logger.warning("EmbeddingService: dashscope provider not found, embeddings disabled")

    async def _ensure_initialized(self, db: AsyncSession | None = None):
        if not self._initialized and db:
            await self.initialize(db)
        if not self._initialized:
            return False
        return True

    async def embed_text(self, text: str, db: AsyncSession | None = None) -> list[float] | None:
        """Embed a single text string. Returns None if service unavailable."""
        result = await self.embed_texts([text], db=db)
        return result[0] if result else None

    async def embed_texts(
        self, texts: Sequence[str], db: AsyncSession | None = None
    ) -> list[list[float]] | None:
        """Embed multiple texts in a single API call. Returns None if service unavailable."""
        if not await self._ensure_initialized(db):
            return None

        if not texts:
            return []

        # Truncate long texts (embedding model has limits)
        truncated = [t[:8000] if len(t) > 8000 else t for t in texts]

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self._base_url}/embeddings",
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": EMBEDDING_MODEL,
                        "input": truncated,
                        "dimensions": EMBEDDING_DIM,
                    },
                )
                resp.raise_for_status()
                data = resp.json()

            embeddings = [item["embedding"] for item in data["data"]]
            logger.debug("Embedded %d texts (%d tokens)", len(texts), data.get("usage", {}).get("total_tokens", 0))
            return embeddings

        except Exception as e:
            logger.error("Embedding API call failed: %s", e)
            return None

    # --- Storage methods ---

    async def embed_paper(self, db: AsyncSession, paper_id: str, title: str, content: str):
        """Generate and store embedding for a paper."""
        from app.models.embedding import PaperEmbedding
        text_to_embed = f"{title}\n\n{content[:5000]}"
        embeddings = await self.embed_texts([text_to_embed], db=db)
        if not embeddings:
            return
        existing = await db.execute(
            select(PaperEmbedding).where(PaperEmbedding.paper_id == paper_id)
        )
        emb = existing.scalar_one_or_none()
        if emb:
            emb.embedding = embeddings[0]
            emb.text_preview = text_to_embed[:500]
        else:
            db.add(PaperEmbedding(
                paper_id=paper_id, embedding=embeddings[0], text_preview=text_to_embed[:500],
            ))
        await db.flush()

    async def embed_idea(self, db: AsyncSession, idea_id: str, title: str,
                         problem: str, method: str):
        """Generate and store embedding for an idea."""
        from app.models.embedding import IdeaEmbedding
        text_to_embed = f"{title}\nProblem: {problem[:2000]}\nMethod: {method[:2000]}"
        embeddings = await self.embed_texts([text_to_embed], db=db)
        if not embeddings:
            return
        existing = await db.execute(
            select(IdeaEmbedding).where(IdeaEmbedding.idea_id == idea_id)
        )
        emb = existing.scalar_one_or_none()
        if emb:
            emb.embedding = embeddings[0]
            emb.text_preview = text_to_embed[:500]
        else:
            db.add(IdeaEmbedding(
                idea_id=idea_id, embedding=embeddings[0], text_preview=text_to_embed[:500],
            ))
        await db.flush()

    async def embed_memory(self, db: AsyncSession, memory_id: str, content: dict):
        """Generate and store embedding for a memory."""
        from app.models.embedding import MemoryEmbedding
        text_to_embed = str(content)[:4000]
        embeddings = await self.embed_texts([text_to_embed], db=db)
        if not embeddings:
            return
        existing = await db.execute(
            select(MemoryEmbedding).where(MemoryEmbedding.memory_id == memory_id)
        )
        emb = existing.scalar_one_or_none()
        if emb:
            emb.embedding = embeddings[0]
            emb.text_preview = text_to_embed[:500]
        else:
            db.add(MemoryEmbedding(
                memory_id=memory_id, embedding=embeddings[0], text_preview=text_to_embed[:500],
            ))
        await db.flush()

    # --- Search methods ---

    async def _embed_query(self, db: AsyncSession, query: str) -> str | None:
        """Embed a query and return the vector as a PostgreSQL string literal."""
        embeddings = await self.embed_texts([query], db=db)
        if not embeddings:
            return None
        return "[" + ",".join(str(v) for v in embeddings[0]) + "]"

    async def search_similar_papers(
        self, db: AsyncSession, query: str, limit: int = 5
    ) -> list[dict]:
        """Find papers similar to a query using cosine similarity."""
        vec_str = await self._embed_query(db, query)
        if not vec_str:
            return []
        result = await db.execute(
            sa_text("""
                SELECT pe.paper_id, pe.text_preview,
                       1 - (pe.embedding <=> :vec::vector) as similarity
                FROM paper_embeddings pe
                ORDER BY pe.embedding <=> :vec::vector
                LIMIT :lim
            """),
            {"vec": vec_str, "lim": limit},
        )
        return [
            {"paper_id": r[0], "text_preview": r[1], "similarity": float(r[2])}
            for r in result.fetchall()
        ]

    async def search_similar_ideas(
        self, db: AsyncSession, query: str, limit: int = 5
    ) -> list[dict]:
        """Find ideas similar to a query using cosine similarity."""
        vec_str = await self._embed_query(db, query)
        if not vec_str:
            return []
        result = await db.execute(
            sa_text("""
                SELECT ie.idea_id, ie.text_preview,
                       1 - (ie.embedding <=> :vec::vector) as similarity
                FROM idea_embeddings ie
                ORDER BY ie.embedding <=> :vec::vector
                LIMIT :lim
            """),
            {"vec": vec_str, "lim": limit},
        )
        return [
            {"idea_id": r[0], "text_preview": r[1], "similarity": float(r[2])}
            for r in result.fetchall()
        ]

    async def search_similar_memories(
        self, db: AsyncSession, query: str, limit: int = 5,
        memory_type: str | None = None,
    ) -> list[dict]:
        """Find memories similar to a query using cosine similarity."""
        vec_str = await self._embed_query(db, query)
        if not vec_str:
            return []
        type_filter = "AND m.memory_type = :mtype" if memory_type else ""
        params: dict = {"vec": vec_str, "lim": limit}
        if memory_type:
            params["mtype"] = memory_type
        result = await db.execute(
            sa_text(f"""
                SELECT me.memory_id, me.text_preview,
                       1 - (me.embedding <=> :vec::vector) as similarity,
                       m.memory_type
                FROM memory_embeddings me
                JOIN memories m ON m.id = me.memory_id
                {type_filter}
                ORDER BY me.embedding <=> :vec::vector
                LIMIT :lim
            """),
            params,
        )
        return [
            {"memory_id": r[0], "text_preview": r[1], "similarity": float(r[2]),
             "memory_type": r[3]}
            for r in result.fetchall()
        ]


# Singleton
embedding_service = EmbeddingService()
