"""Memory retriever node — loads relevant memories from previous runs.

This node does NOT call an LLM. It performs DB queries to retrieve memories:
1. Type-based retrieval: dead_end, idea, critic, preference memories
2. Semantic retrieval (if embeddings exist): finds similar memories based on
   paper content using pgvector cosine similarity
"""

import logging

from app.agents.state import IdeaGenerationState
from app.services.memory_service import memory_service

logger = logging.getLogger(__name__)


async def memory_retriever_node(state: IdeaGenerationState) -> dict:
    """Retrieve memories from previous runs for the current project."""
    from app.database import async_session

    project_id = state["project_id"]
    retrieved: list[dict] = []

    try:
        async with async_session() as db:
            # 1. Type-based retrieval
            memories = await memory_service.search_memories(
                db,
                project_id=project_id,
                memory_types=["dead_end", "idea", "critic", "preference"],
                limit=30,
            )

            for mem in memories:
                retrieved.append({
                    "type": mem.memory_type,
                    "content": mem.content,
                    "source": mem.source,
                    "created_at": mem.created_at.isoformat() if mem.created_at else "",
                })

            # 2. Semantic retrieval — find memories related to input papers
            try:
                from app.services.embedding_service import embedding_service
                papers = state.get("parsed_papers", [])
                if papers:
                    query = " ".join(p.get("title", "") for p in papers[:3])
                    if query.strip():
                        similar = await embedding_service.search_similar_memories(
                            db, query, limit=10, memory_type=None,
                        )
                        seen_ids = {m.get("source_id") for m in retrieved}
                        for s in similar:
                            if s["memory_id"] not in seen_ids and s["similarity"] > 0.5:
                                retrieved.append({
                                    "type": s.get("memory_type", "unknown"),
                                    "content": {"text_preview": s["text_preview"]},
                                    "source": "semantic_search",
                                    "similarity": s["similarity"],
                                })
            except Exception as e:
                logger.debug("Semantic memory search skipped: %s", e)

        logger.info(
            "Retrieved %d memories for project %s (dead_end=%d, idea=%d, critic=%d, preference=%d)",
            len(retrieved),
            project_id,
            sum(1 for m in retrieved if m["type"] == "dead_end"),
            sum(1 for m in retrieved if m["type"] == "idea"),
            sum(1 for m in retrieved if m["type"] == "critic"),
            sum(1 for m in retrieved if m["type"] == "preference"),
        )

    except Exception as e:
        logger.warning("Failed to retrieve memories: %s", e)

    return {
        "retrieved_memories": retrieved,
        "current_step": "memory_retriever_done",
    }
