"""Critic Agent — evaluates research ideas with enhanced review criteria.

Enhanced with ARIS patterns: "So what?" test, reviewer's likely objection,
strongest failure mode analysis.
"""

import logging

from app.agents.state import CritiquedIdea, IdeaGenerationState
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a rigorous senior ML reviewer (NeurIPS/ICML level). Evaluate each proposed research idea through five gates:

1. Evidence Gate: Is the hypothesis grounded in existing evidence? Are the supporting findings strong enough?
2. Feasibility Gate: Can this be implemented with reasonable resources? Are compute/data requirements realistic?
3. Novelty Gate: Is this truly different from existing work? Is it more than just "apply X to Y"?
4. Experiment Gate: Are baseline, dataset, metrics, and ablation clear enough to start?
5. "So What?" Gate: If the experiment succeeds, does it change how people think? Is the finding actionable or just interesting?

For each idea, provide:
- title: The idea title
- problem_statement: The problem it addresses
- proposed_method: The proposed approach
- novelty_analysis: Your assessment of its novelty
- feasibility_score: A score from 0.0 to 1.0
- critique: Detailed critique covering all five gates
- verdict: "pass" (ready to pursue), "revise" (promising but needs work), or "reject" (not viable)
- suggestions: Specific, actionable suggestions for improvement
- reviewer_objection: The SINGLE strongest objection a top-venue reviewer would raise (be specific — "The baseline comparison is unfair because..." not just "weak baselines")
- contribution_type: Carried from input or reassessed — "empirical", "method", "theory", or "diagnostic"
- risk_level: Carried from input or reassessed — "low", "medium", or "high"

Be constructive but BRUTALLY honest. A good critic saves months of wasted research time. Don't sugarcoat — if an idea is "apply X to Y" with no deeper insight, say so and reject it.

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def critic_node(state: IdeaGenerationState) -> dict:
    """Critique generated ideas through five-gate evaluation."""
    logger.info("Critic: Evaluating %d ideas", len(state["raw_ideas"]))

    ideas_text = "\n\n".join(
        f"### Idea ({idea.get('contribution_type', 'unknown')}, risk={idea.get('risk_level', 'unknown')}): {idea['title']}\n"
        f"Problem: {idea['problem_statement']}\n"
        f"Method: {idea['proposed_method']}\n"
        f"Novelty: {idea['novelty_analysis']}\n"
        f"Effort: {idea.get('estimated_effort', 'unknown')}"
        for idea in state["raw_ideas"]
    )

    evidence_context = "\n".join(
        f"- [{e['evidence_type']}]: {e['description'][:100]}"
        for e in state["evidence"][:8]
    )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## Ideas to Evaluate:\n{ideas_text}\n\n"
                    f"## Available Evidence:\n{evidence_context}\n\n"
                    "Evaluate each idea through all five gates. For each, provide the single strongest "
                    "reviewer objection. Be rigorous — kill bad ideas early to save research time."
                ),
            },
        ]
        response = await llm_client.generate(
            agent_name="critic",
            messages=messages,
        )

        critiqued = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for c in parsed:
                critiqued.append(
                    CritiquedIdea(
                        idea_id=c.get("idea_id", ""),
                        title=c.get("title", ""),
                        problem_statement=c.get("problem_statement", ""),
                        proposed_method=c.get("proposed_method", ""),
                        novelty_analysis=c.get("novelty_analysis", ""),
                        feasibility_score=float(c.get("feasibility_score", 0.5)),
                        critique=c.get("critique", ""),
                        verdict=c.get("verdict", "revise"),
                        suggestions=c.get("suggestions", []),
                        reviewer_objection=c.get("reviewer_objection", ""),
                        contribution_type=c.get("contribution_type", "empirical"),
                        risk_level=c.get("risk_level", "medium"),
                    )
                )
        else:
            for idea in state["raw_ideas"]:
                critiqued.append(
                    CritiquedIdea(
                        idea_id=idea["idea_id"],
                        title=idea["title"],
                        problem_statement=idea["problem_statement"],
                        proposed_method=idea["proposed_method"],
                        novelty_analysis=idea["novelty_analysis"],
                        feasibility_score=0.5,
                        critique=response.content[:500],
                        verdict="revise",
                        suggestions=["Review formatting of critique output"],
                        reviewer_objection="Unable to parse structured output",
                        contribution_type=idea.get("contribution_type", "empirical"),
                        risk_level=idea.get("risk_level", "medium"),
                    )
                )

        passed = sum(1 for c in critiqued if c["verdict"] == "pass")
        revised = sum(1 for c in critiqued if c["verdict"] == "revise")
        rejected = sum(1 for c in critiqued if c["verdict"] == "reject")
        logger.info("Critic: %d pass, %d revise, %d reject", passed, revised, rejected)

        return {"critiqued_ideas": critiqued, "current_step": "critic_done"}

    except Exception as e:
        logger.error(f"Critic failed: {e}")
        return {"errors": [f"Critic error: {e}"], "current_step": "critic_error"}
