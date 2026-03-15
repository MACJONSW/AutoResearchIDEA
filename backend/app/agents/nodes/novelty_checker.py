"""Novelty Checker Agent — verifies idea novelty against recent literature via arXiv.

Inspired by ARIS novelty-check skill: multi-source search + LLM cross-verification.
Runs after critic, before experiment_planner.
"""

import logging

from app.agents.state import IdeaGenerationState, NoveltyResult
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client
from app.tools.arxiv import search_arxiv

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research novelty verification expert. Given a research idea and recent literature found via arXiv search, assess the idea's novelty.

For each idea, output:
- idea_id: The idea's ID
- novelty_score: 0-10 scale (10 = completely novel, 0 = already published)
- closest_work: Title and brief description of the most similar existing work
- differentiation: What specifically makes this idea different from the closest work
- recommendation: One of "proceed" (novel enough), "proceed_with_caution" (partially novel, needs careful positioning), "abandon" (already done)
- positioning: How to frame the contribution to maximize novelty perception (1-2 sentences)

RULES:
- Be BRUTALLY honest. False novelty claims waste months of research time.
- "Applying X to Y" is NOT novel unless the application reveals surprising insights.
- Check both the METHOD and the EXPERIMENTAL SETTING for novelty.
- If the method is not novel but the FINDING would be novel, say so explicitly.
- Recent arXiv papers (last 6 months) matter most — the field moves fast.

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def novelty_checker_node(state: IdeaGenerationState) -> dict:
    """Check novelty of critiqued ideas against arXiv literature."""
    passed_ideas = [
        idea for idea in state["critiqued_ideas"]
        if idea.get("verdict") in ("pass", "revise")
    ]

    if not passed_ideas:
        logger.info("Novelty Checker: No ideas to check")
        return {"novelty_results": [], "current_step": "novelty_checker_done"}

    logger.info("Novelty Checker: Checking %d ideas", len(passed_ideas))

    # Search arXiv for each idea
    all_search_results = {}
    for idea in passed_ideas:
        idea_id = idea.get("idea_id", "")
        title = idea.get("title", "")
        method = idea.get("proposed_method", "")

        # Generate multiple search queries per idea
        queries = [
            title,
            method[:80] if method else title,
            f"{title.split(':')[0] if ':' in title else title[:40]}",
        ]

        results = []
        for q in queries:
            if not q.strip():
                continue
            found = await search_arxiv(q, max_results=5)
            for r in found:
                if not any(existing["id"] == r["id"] for existing in results):
                    results.append(r)

        all_search_results[idea_id] = results[:10]  # Top 10 per idea
        logger.info("Novelty Checker: Found %d arXiv papers for idea '%s'", len(results), title[:50])

    # Also search for similar existing ideas via vector DB
    existing_similar: dict[str, list[dict]] = {}
    try:
        from app.database import async_session
        from app.services.embedding_service import embedding_service
        async with async_session() as db:
            for idea in passed_ideas:
                idea_id = idea.get("idea_id", "")
                title = idea.get("title", "")
                method = idea.get("proposed_method", "")
                query = f"{title} {method[:200]}"
                similar = await embedding_service.search_similar_ideas(db, query, limit=3)
                if similar:
                    existing_similar[idea_id] = similar
    except Exception as e:
        logger.debug("Vector search for similar ideas skipped: %s", e)

    # Build context for LLM
    ideas_with_literature = []
    for idea in passed_ideas:
        idea_id = idea.get("idea_id", "")
        arxiv_hits = all_search_results.get(idea_id, [])
        lit_text = "\n".join(
            f"  - [{r['id']}, {r['published']}] {r['title']}: {r['abstract'][:200]}"
            for r in arxiv_hits[:7]
        )
        ideas_with_literature.append(
            f"### Idea (id={idea_id}): {idea['title']}\n"
            f"Problem: {idea['problem_statement'][:200]}\n"
            f"Method: {idea['proposed_method'][:200]}\n"
            f"Related arXiv papers:\n{lit_text if lit_text else '  (no closely matching papers found)'}"
            + (
                f"\nSimilar existing ideas in our DB:\n"
                + "\n".join(
                    f"  - [sim={s['similarity']:.2f}] {s['text_preview'][:200]}"
                    for s in existing_similar.get(idea_id, [])
                )
                if existing_similar.get(idea_id) else ""
            )
        )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "## Ideas to Check for Novelty:\n\n"
                    + "\n\n".join(ideas_with_literature)
                    + "\n\nFor each idea, assess novelty against the arXiv papers found. "
                    "Be brutally honest — false novelty claims waste months."
                ),
            },
        ]
        response = await llm_client.generate(
            agent_name="novelty_checker",
            messages=messages,
        )

        novelty_results = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for nr in parsed:
                novelty_results.append(
                    NoveltyResult(
                        idea_id=nr.get("idea_id", ""),
                        novelty_score=float(nr.get("novelty_score", 5.0)),
                        closest_work=nr.get("closest_work", "Unknown"),
                        differentiation=nr.get("differentiation", ""),
                        recommendation=nr.get("recommendation", "proceed_with_caution"),
                        positioning=nr.get("positioning", ""),
                    )
                )
        else:
            for idea in passed_ideas:
                novelty_results.append(
                    NoveltyResult(
                        idea_id=idea.get("idea_id", ""),
                        novelty_score=5.0,
                        closest_work="Unable to parse novelty check output",
                        differentiation="",
                        recommendation="proceed_with_caution",
                        positioning="",
                    )
                )

        logger.info("Novelty Checker: Checked %d ideas", len(novelty_results))
        for nr in novelty_results:
            logger.info(
                "  %s: score=%.1f, recommendation=%s",
                nr["idea_id"], nr["novelty_score"], nr["recommendation"],
            )

        return {"novelty_results": novelty_results, "current_step": "novelty_checker_done"}

    except Exception as e:
        logger.error(f"Novelty Checker failed: {e}")
        return {
            "errors": [f"Novelty Checker error: {e}"],
            "current_step": "novelty_checker_done",
        }
