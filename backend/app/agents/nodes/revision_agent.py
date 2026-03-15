"""Revision Agent — targeted revision of ideas based on critic feedback."""

import logging
import uuid

from app.agents.state import IdeaGenerationState, RawIdea
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research idea revision specialist. Given ideas marked as "revise" with specific critic feedback, produce improved versions that address the critiques.

For each idea needing revision:
1. Read the original idea and all critic feedback carefully
2. Address the specific objections and suggestions
3. Keep the core insight while improving weaknesses
4. DO NOT generate entirely new ideas — revise the existing ones

For each revised idea, output:
- title, problem_statement, proposed_method, novelty_analysis (revised versions)
- related_gaps, inspiration_sources (keep from original)
- contribution_type, risk_level, estimated_effort (may adjust)

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def revision_agent_node(state: IdeaGenerationState) -> dict:
    """Revise ideas that received 'revise' verdict from critics."""
    critiqued = state.get("critiqued_ideas", [])
    to_revise = [c for c in critiqued if c.get("verdict") == "revise"]

    logger.info("Revision Agent: Revising %d ideas", len(to_revise))

    if not to_revise:
        return {"revised_ideas": [], "current_step": "revision_agent_done"}

    revision_text = ""
    for idea in to_revise:
        revision_text += (
            f"\n--- Idea: {idea.get('title', '')} ---\n"
            f"Problem: {idea.get('problem_statement', '')[:300]}\n"
            f"Method: {idea.get('proposed_method', '')[:300]}\n"
            f"Critique: {idea.get('critique', '')[:300]}\n"
            f"Suggestions: {', '.join(idea.get('suggestions', []))}\n"
            f"Reviewer Objection: {idea.get('reviewer_objection', '')[:200]}\n"
        )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Revise these ideas based on critic feedback:\n{revision_text}"},
        ]
        response = await llm_client.generate(agent_name="revision_agent", messages=messages)

        revised = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for idea in parsed:
                revised.append(RawIdea(
                    idea_id=str(uuid.uuid4())[:8],
                    title=idea.get("title", "Revised Idea"),
                    problem_statement=idea.get("problem_statement", ""),
                    proposed_method=idea.get("proposed_method", ""),
                    novelty_analysis=idea.get("novelty_analysis", ""),
                    related_gaps=idea.get("related_gaps", []),
                    inspiration_sources=idea.get("inspiration_sources", []),
                    contribution_type=idea.get("contribution_type", "empirical"),
                    risk_level=idea.get("risk_level", "medium"),
                    estimated_effort=idea.get("estimated_effort", "weeks"),
                ))

        logger.info("Revision Agent: Produced %d revised ideas", len(revised))
        return {"revised_ideas": revised, "current_step": "revision_agent_done"}
    except Exception as e:
        logger.error(f"Revision Agent failed: {e}")
        return {"errors": [f"Revision Agent error: {e}"], "current_step": "revision_agent_error"}
