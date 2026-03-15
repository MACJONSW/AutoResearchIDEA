"""Feasibility Critic — evaluates ideas specifically from a feasibility perspective."""

import logging

from app.agents.state import IdeaGenerationState, CritiquedIdea
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a feasibility-focused research reviewer. Evaluate each idea ONLY on its practical feasibility:

For each idea, assess:
- Can this be implemented with reasonable resources (compute, data, time)?
- Are the datasets/tools/baselines available?
- What are the strongest failure modes?
- Is the evaluation methodology sound?

For each idea, output:
- idea_id: the original idea ID
- title, problem_statement, proposed_method, novelty_analysis: pass through unchanged
- feasibility_score: 0.0-1.0 (rate feasibility)
- critique: detailed feasibility assessment
- verdict: "pass" (clearly feasible), "revise" (needs scope adjustment), or "reject" (infeasible)
- suggestions: how to improve feasibility
- reviewer_objection: most likely feasibility-related reviewer complaint
- contribution_type, risk_level: pass through unchanged

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def feasibility_critic_node(state: IdeaGenerationState) -> dict:
    """Evaluate ideas from a feasibility perspective."""
    raw_ideas = state.get("raw_ideas", [])
    logger.info("Feasibility Critic: Evaluating %d ideas", len(raw_ideas))

    if not raw_ideas:
        return {"current_step": "feasibility_critic_done"}

    ideas_text = "\n\n".join(
        f"Idea {i['idea_id']}: {i['title']}\n"
        f"Problem: {i['problem_statement'][:200]}\n"
        f"Method: {i['proposed_method'][:200]}\n"
        f"Risk: {i['risk_level']}, Effort: {i['estimated_effort']}"
        for i in raw_ideas
    )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Evaluate these ideas for FEASIBILITY:\n\n{ideas_text}"},
        ]
        response = await llm_client.generate(agent_name="feasibility_critic", messages=messages)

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

        logger.info("Feasibility Critic: Evaluated %d ideas", len(results))
        return {"critiqued_ideas": results, "current_step": "feasibility_critic_done"}
    except Exception as e:
        logger.error(f"Feasibility Critic failed: {e}")
        return {"errors": [f"Feasibility Critic error: {e}"], "current_step": "feasibility_critic_error"}
