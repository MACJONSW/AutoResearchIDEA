"""Novelty Critic — evaluates ideas specifically from a novelty perspective."""

import logging

from app.agents.state import IdeaGenerationState, CritiquedIdea
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a novelty-focused research reviewer. Evaluate each idea ONLY on its novelty dimension:

For each idea, assess:
- Is this genuinely new, or a trivial extension of existing work?
- Does it challenge assumptions or just apply known techniques?
- Would reviewers say "this has been done before"?

For each idea, output:
- idea_id: the original idea ID
- title, problem_statement, proposed_method, novelty_analysis: pass through unchanged
- feasibility_score: 0.0-1.0 (rate novelty, not feasibility)
- critique: detailed novelty assessment
- verdict: "pass" (genuinely novel), "revise" (needs better positioning), or "reject" (not novel enough)
- suggestions: how to increase novelty
- reviewer_objection: most likely novelty-related reviewer complaint
- contribution_type, risk_level: pass through unchanged

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def novelty_critic_node(state: IdeaGenerationState) -> dict:
    """Evaluate ideas from a novelty perspective."""
    raw_ideas = state.get("raw_ideas", [])
    logger.info("Novelty Critic: Evaluating %d ideas", len(raw_ideas))

    if not raw_ideas:
        return {"current_step": "novelty_critic_done"}

    ideas_text = "\n\n".join(
        f"Idea {i['idea_id']}: {i['title']}\n"
        f"Problem: {i['problem_statement'][:200]}\n"
        f"Method: {i['proposed_method'][:200]}\n"
        f"Novelty: {i['novelty_analysis'][:200]}"
        for i in raw_ideas
    )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Evaluate these ideas for NOVELTY:\n\n{ideas_text}"},
        ]
        response = await llm_client.generate(agent_name="novelty_critic", messages=messages)

        results = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for item in parsed:
                results.append(CritiquedIdea(
                    idea_id=item.get("idea_id", ""),
                    title=item.get("title", ""),
                    problem_statement=item.get("problem_statement", ""),
                    proposed_method=item.get("proposed_method", ""),
                    novelty_analysis=item.get("novelty_analysis", ""),
                    feasibility_score=item.get("feasibility_score", 0.5),
                    critique=item.get("critique", ""),
                    verdict=item.get("verdict", "revise"),
                    suggestions=item.get("suggestions", []),
                    reviewer_objection=item.get("reviewer_objection", ""),
                    contribution_type=item.get("contribution_type", "empirical"),
                    risk_level=item.get("risk_level", "medium"),
                ))

        logger.info("Novelty Critic: Evaluated %d ideas", len(results))
        return {"critiqued_ideas": results, "current_step": "novelty_critic_done"}
    except Exception as e:
        logger.error(f"Novelty Critic failed: {e}")
        return {"errors": [f"Novelty Critic error: {e}"], "current_step": "novelty_critic_error"}
