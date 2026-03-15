"""Critic Agent - evaluates and critiques generated research ideas."""

import logging

from app.agents.state import CritiquedIdea, IdeaGenerationState
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a rigorous research idea critic. Evaluate each proposed research idea on four dimensions:

1. Evidence Gate: Is there sufficient supporting evidence? Is the hypothesis grounded?
2. Feasibility Gate: Can this be implemented? Are the resource requirements reasonable?
3. Novelty Gate: Is this truly different from existing work? Not just a restatement?
4. Experiment Gate: Are baseline, dataset, metrics, and ablation clear enough to start?

For each idea, provide:
- title: The idea title
- problem_statement: The problem it addresses
- proposed_method: The proposed approach
- novelty_analysis: Your assessment of its novelty
- feasibility_score: A score from 0.0 to 1.0
- critique: Detailed critique covering all four gates
- verdict: "pass" (ready to pursue), "revise" (promising but needs work), or "reject" (not viable)
- suggestions: Specific suggestions for improvement

Be constructive but honest. A good critic helps ideas get better, not just blocks them.

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def critic_node(state: IdeaGenerationState) -> dict:
    """Critique generated ideas through four-gate evaluation."""
    logger.info("Critic: Evaluating %d ideas", len(state["raw_ideas"]))

    ideas_text = "\n\n".join(
        f"### Idea: {idea['title']}\n"
        f"Problem: {idea['problem_statement']}\n"
        f"Method: {idea['proposed_method']}\n"
        f"Novelty: {idea['novelty_analysis']}"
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
                    "Evaluate each idea through the four gates. Be rigorous but constructive."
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
