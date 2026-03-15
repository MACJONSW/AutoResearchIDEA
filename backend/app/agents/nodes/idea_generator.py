"""Idea Generator Agent - generates research ideas from gaps and methods."""

import logging
import uuid

from app.agents.state import IdeaGenerationState, RawIdea
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a creative research idea generator. Given research gaps, methods, and evidence from scientific papers, propose novel and feasible research ideas.

For each idea, provide:
- title: A concise, descriptive title
- problem_statement: What problem does this idea address?
- proposed_method: How would you approach solving it?
- novelty_analysis: Why is this novel compared to existing work?
- related_gaps: Which gap IDs does this address?
- inspiration_sources: Which papers or methods inspired this?

Generate ideas across different risk/reward profiles:
- Conservative: Small improvements to existing methods
- Balanced: Meaningful contributions with reasonable risk
- Novel: Creative new approaches with higher risk but higher potential

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def idea_generator_node(state: IdeaGenerationState) -> dict:
    """Generate research ideas based on identified gaps."""
    logger.info("Idea Generator: Creating ideas from %d gaps", len(state["gaps"]))

    gaps_summary = "\n".join(
        f"- Gap {g['gap_id']} ({g['gap_type']}, {g['importance']}): {g['description']}"
        for g in state["gaps"]
    )

    methods_summary = "\n".join(
        f"- {m['method_name']}: {m['description'][:150]}"
        for m in state["methods"]
    )

    evidence_summary = "\n".join(
        f"- [{e['evidence_type']}]: {e['description'][:150]}"
        for e in state["evidence"][:10]
    )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## Research Gaps:\n{gaps_summary}\n\n"
                    f"## Available Methods:\n{methods_summary}\n\n"
                    f"## Key Evidence:\n{evidence_summary}\n\n"
                    "Generate 5-8 diverse research ideas that address these gaps. "
                    "Include a mix of conservative, balanced, and novel approaches."
                ),
            },
        ]
        response = await llm_client.generate(
            agent_name="idea_generator",
            messages=messages,
        )

        ideas = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for idea in parsed:
                ideas.append(
                    RawIdea(
                        idea_id=str(uuid.uuid4())[:8],
                        title=idea.get("title", "Untitled Idea"),
                        problem_statement=idea.get("problem_statement", ""),
                        proposed_method=idea.get("proposed_method", ""),
                        novelty_analysis=idea.get("novelty_analysis", ""),
                        related_gaps=idea.get("related_gaps", []),
                        inspiration_sources=idea.get("inspiration_sources", []),
                    )
                )
        else:
            ideas.append(
                RawIdea(
                    idea_id=str(uuid.uuid4())[:8],
                    title="Generated Idea",
                    problem_statement=response.content[:500],
                    proposed_method="",
                    novelty_analysis="",
                    related_gaps=[],
                    inspiration_sources=[],
                )
            )

        logger.info("Idea Generator: Created %d ideas", len(ideas))
        return {"raw_ideas": ideas, "current_step": "idea_generator_done"}

    except Exception as e:
        logger.error(f"Idea Generator failed: {e}")
        return {"errors": [f"Idea Generator error: {e}"], "current_step": "idea_generator_error"}
