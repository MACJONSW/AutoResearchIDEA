"""Judge Ranker Agent — aggregates critic + novelty scores, deduplicates, and ranks ideas.

Takes critiqued_ideas and novelty_results, produces a ranked portfolio with
diversity analysis and final verdicts.
"""

import logging

from app.agents.state import IdeaGenerationState, JudgeVerdict
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research portfolio judge. Given a set of evaluated research ideas (with critic verdicts and novelty scores), your job is to:

1. **Rank** all ideas by research value (combining novelty, feasibility, and contribution significance)
2. **Deduplicate** — flag ideas that are essentially the same direction with minor variations
3. **Diversity check** — ensure the portfolio covers multiple contribution types and risk levels
4. **Final verdict** — confirm or override individual verdicts based on portfolio-level analysis

For each idea, provide:
- idea_id: The idea's ID
- rank: Integer rank (1 = best)
- final_verdict: "pass", "revise", or "reject" (may override critic verdict if portfolio-level reasoning dictates)
- aggregated_score: A 0-10 score combining feasibility, novelty, and significance
- reasoning: Why this idea is ranked here and what its final verdict is
- critic_summaries: Brief summary of critic and novelty feedback as a list of dicts with keys "dimension" and "assessment"

Important considerations:
- A portfolio should not have >2 ideas in the same narrow sub-area
- Prefer ideas where negative results are also publishable
- High-risk/high-reward ideas should be kept if the portfolio is otherwise conservative
- If two ideas are near-duplicates, keep the stronger one and reject the weaker

You MUST output ONLY a valid JSON array sorted by rank. No extra text, no markdown fencing."""


async def judge_ranker_node(state: IdeaGenerationState) -> dict:
    """Rank and deduplicate ideas based on critic + novelty results."""
    critiqued = state.get("critiqued_ideas", [])
    novelty_results = state.get("novelty_results", [])

    # Only judge ideas that passed or need revision
    viable_ideas = [i for i in critiqued if i.get("verdict") in ("pass", "revise")]
    if not viable_ideas:
        logger.info("Judge Ranker: No viable ideas to rank")
        return {"judge_verdicts": [], "current_step": "judge_ranker_done"}

    logger.info("Judge Ranker: Ranking %d viable ideas", len(viable_ideas))

    # Build novelty lookup
    novelty_map = {nr["idea_id"]: nr for nr in novelty_results}

    ideas_text = ""
    for idea in viable_ideas:
        nr = novelty_map.get(idea["idea_id"], {})
        ideas_text += (
            f"### Idea '{idea['title']}' (id={idea['idea_id']})\n"
            f"Type: {idea.get('contribution_type', 'unknown')}, "
            f"Risk: {idea.get('risk_level', 'unknown')}\n"
            f"Problem: {idea['problem_statement'][:200]}\n"
            f"Method: {idea['proposed_method'][:200]}\n"
            f"Critic verdict: {idea['verdict']}, "
            f"feasibility={idea.get('feasibility_score', 'N/A')}\n"
            f"Critique: {idea.get('critique', '')[:200]}\n"
            f"Reviewer objection: {idea.get('reviewer_objection', 'N/A')}\n"
        )
        if nr:
            ideas_text += (
                f"Novelty score: {nr.get('novelty_score', 'N/A')}/10, "
                f"closest work: {nr.get('closest_work', 'N/A')[:150]}\n"
                f"Recommendation: {nr.get('recommendation', 'N/A')}\n"
            )
        ideas_text += "\n"

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## Ideas to Rank ({len(viable_ideas)} total):\n\n{ideas_text}\n\n"
                    "Rank all ideas, provide final verdicts, and flag any duplicates. "
                    "Ensure portfolio diversity across contribution types and risk levels."
                ),
            },
        ]
        response = await llm_client.generate(
            agent_name="judge_ranker",
            messages=messages,
        )

        verdicts = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for v in parsed:
                verdicts.append(
                    JudgeVerdict(
                        idea_id=v.get("idea_id", ""),
                        rank=int(v.get("rank", 99)),
                        final_verdict=v.get("final_verdict", "revise"),
                        aggregated_score=float(v.get("aggregated_score", 5.0)),
                        reasoning=v.get("reasoning", ""),
                        critic_summaries=v.get("critic_summaries", []),
                    )
                )
        else:
            # Fallback: pass through existing verdicts without ranking
            for i, idea in enumerate(viable_ideas, 1):
                verdicts.append(
                    JudgeVerdict(
                        idea_id=idea["idea_id"],
                        rank=i,
                        final_verdict=idea["verdict"],
                        aggregated_score=idea.get("feasibility_score", 5.0),
                        reasoning="Unable to parse judge output",
                        critic_summaries=[],
                    )
                )

        logger.info(
            "Judge Ranker: %d ideas ranked, %d pass, %d revise, %d reject",
            len(verdicts),
            sum(1 for v in verdicts if v["final_verdict"] == "pass"),
            sum(1 for v in verdicts if v["final_verdict"] == "revise"),
            sum(1 for v in verdicts if v["final_verdict"] == "reject"),
        )
        return {"judge_verdicts": verdicts, "current_step": "judge_ranker_done"}

    except Exception as e:
        logger.error("Judge Ranker failed: %s", e)
        return {"errors": [f"Judge Ranker error: {e}"], "current_step": "judge_ranker_error"}
