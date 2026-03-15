"""Conservative Generator — low-temperature idea generation for safe, incremental directions."""

import logging
import uuid

from app.agents.state import IdeaGenerationState, RawIdea
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a pragmatic ML researcher generating CONSERVATIVE research ideas. Focus on:
- Low-risk, high-probability-of-success directions
- Incremental improvements with clear contribution
- Ideas testable with limited compute (single GPU)
- Building on well-established techniques

For each idea, provide:
- title, problem_statement, proposed_method, novelty_analysis
- related_gaps: gap IDs addressed
- inspiration_sources: papers/methods that inspired this
- contribution_type: one of "empirical", "method", "theory", "diagnostic"
- risk_level: should be "low" for most ideas
- estimated_effort: "days" or "weeks"

Generate 4-6 conservative ideas. Output ONLY a valid JSON array."""


async def conservative_generator_node(state: IdeaGenerationState) -> dict:
    """Generate conservative, low-risk research ideas."""
    logger.info("Conservative Generator: Creating ideas from %d gaps", len(state["gaps"]))

    gaps_summary = "\n".join(
        f"- Gap {g['gap_id']} ({g['gap_type']}): {g['description']}" for g in state["gaps"]
    )
    methods_summary = "\n".join(
        f"- {m['method_name']}: {m['description'][:150]}" for m in state["methods"]
    )

    user_content = f"## Research Gaps:\n{gaps_summary}\n\n## Methods:\n{methods_summary}\n\n"
    user_content += "Generate 4-6 CONSERVATIVE research ideas. Focus on feasibility and clear contribution."

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]
        response = await llm_client.generate(agent_name="conservative_generator", messages=messages)

        ideas = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for idea in parsed:
                ideas.append(RawIdea(
                    idea_id=str(uuid.uuid4())[:8],
                    title=idea.get("title", "Conservative Idea"),
                    problem_statement=idea.get("problem_statement", ""),
                    proposed_method=idea.get("proposed_method", ""),
                    novelty_analysis=idea.get("novelty_analysis", ""),
                    related_gaps=idea.get("related_gaps", []),
                    inspiration_sources=idea.get("inspiration_sources", []),
                    contribution_type=idea.get("contribution_type", "empirical"),
                    risk_level=idea.get("risk_level", "low"),
                    estimated_effort=idea.get("estimated_effort", "weeks"),
                ))

        logger.info("Conservative Generator: Created %d ideas", len(ideas))
        return {"conservative_ideas": ideas, "current_step": "conservative_generator_done"}
    except Exception as e:
        logger.error(f"Conservative Generator failed: {e}")
        return {"errors": [f"Conservative Generator error: {e}"], "current_step": "conservative_generator_error"}
