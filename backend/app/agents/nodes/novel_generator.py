"""Novel Generator — high-temperature idea generation for bold, cross-domain ideas."""

import logging
import uuid

from app.agents.state import IdeaGenerationState, RawIdea
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a creative ML researcher generating NOVEL, potentially transformative research ideas. Focus on:
- Cross-domain inspiration and unexpected connections
- Ideas that challenge assumptions in the field
- High-risk, high-reward directions
- Ideas where even negative results would be informative

CRITICAL: "Apply X to Y" is the LOWEST form of research. Push deeper: WHY would X work for Y? What surprising mechanism is at play?

For each idea, provide:
- title, problem_statement, proposed_method, novelty_analysis
- related_gaps: gap IDs addressed
- inspiration_sources: papers/methods that inspired this
- contribution_type: one of "empirical", "method", "theory", "diagnostic"
- risk_level: should be "medium" or "high"
- estimated_effort: "weeks" or "months"

Generate 4-6 novel ideas across different contribution types. Output ONLY a valid JSON array."""


async def novel_generator_node(state: IdeaGenerationState) -> dict:
    """Generate novel, high-risk research ideas."""
    logger.info("Novel Generator: Creating ideas from %d gaps", len(state["gaps"]))

    gaps_summary = "\n".join(
        f"- Gap {g['gap_id']} ({g['gap_type']}): {g['description']}" for g in state["gaps"]
    )
    methods_summary = "\n".join(
        f"- {m['method_name']}: {m['description'][:150]}" for m in state["methods"]
    )

    landscape = state.get("landscape_map")
    landscape_text = ""
    if landscape and landscape.get("open_problems"):
        landscape_text = "\n## Open Problems:\n" + "\n".join(
            f"- {p}" for p in landscape["open_problems"][:5]
        )

    user_content = f"## Research Gaps:\n{gaps_summary}\n\n## Methods:\n{methods_summary}\n"
    if landscape_text:
        user_content += landscape_text + "\n"
    user_content += "\nGenerate 4-6 NOVEL research ideas. Be bold and creative. Challenge assumptions."

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]
        response = await llm_client.generate(agent_name="novel_generator", messages=messages)

        ideas = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for idea in parsed:
                ideas.append(RawIdea(
                    idea_id=str(uuid.uuid4())[:8],
                    title=idea.get("title", "Novel Idea"),
                    problem_statement=idea.get("problem_statement", ""),
                    proposed_method=idea.get("proposed_method", ""),
                    novelty_analysis=idea.get("novelty_analysis", ""),
                    related_gaps=idea.get("related_gaps", []),
                    inspiration_sources=idea.get("inspiration_sources", []),
                    contribution_type=idea.get("contribution_type", "method"),
                    risk_level=idea.get("risk_level", "high"),
                    estimated_effort=idea.get("estimated_effort", "months"),
                ))

        logger.info("Novel Generator: Created %d ideas", len(ideas))
        return {"novel_ideas": ideas, "current_step": "novel_generator_done"}
    except Exception as e:
        logger.error(f"Novel Generator failed: {e}")
        return {"errors": [f"Novel Generator error: {e}"], "current_step": "novel_generator_error"}
