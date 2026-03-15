"""Judge Agent — aggregates multi-critic results, ranks ideas, makes final verdicts."""

import logging

from app.agents.state import IdeaGenerationState, JudgeVerdict
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a senior research judge. Given ideas with critiques from multiple reviewers (novelty critic, feasibility critic, etc.), make final decisions.

For each idea:
1. Aggregate all critic feedback into a balanced assessment
2. Assign a final verdict: "pass", "revise", or "reject"
3. Assign a rank (1 = best)
4. Compute an aggregated score (0.0-1.0)

De-duplicate near-identical ideas (keep the stronger version).

For each idea, output:
- idea_id: the original idea ID
- rank: integer rank (1 = best)
- final_verdict: "pass", "revise", or "reject"
- aggregated_score: 0.0-1.0
- reasoning: why this verdict and rank
- critic_summaries: [{dimension, verdict, score}] from each critic

You MUST output ONLY a valid JSON array sorted by rank. No extra text, no markdown fencing."""


async def judge_node(state: IdeaGenerationState) -> dict:
    """Aggregate critic results and rank ideas."""
    critiqued = state.get("critiqued_ideas", [])
    logger.info("Judge: Evaluating %d critiqued ideas", len(critiqued))

    if not critiqued:
        return {"judge_verdicts": [], "current_step": "judge_done"}

    # Group critiques by idea_id
    by_idea: dict[str, list] = {}
    for c in critiqued:
        iid = c.get("idea_id", "")
        by_idea.setdefault(iid, []).append(c)

    critique_text = ""
    for iid, critiques in by_idea.items():
        critique_text += f"\n--- Idea {iid}: {critiques[0].get('title', '')} ---\n"
        for c in critiques:
            critique_text += (
                f"  Critic verdict={c.get('verdict')}, score={c.get('feasibility_score')}\n"
                f"  Critique: {c.get('critique', '')[:200]}\n"
                f"  Objection: {c.get('reviewer_objection', '')[:100]}\n"
            )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Judge these ideas based on critic feedback:\n{critique_text}"},
        ]
        response = await llm_client.generate(agent_name="judge", messages=messages)

        verdicts = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for item in parsed:
                verdicts.append(JudgeVerdict(
                    idea_id=item.get("idea_id", ""),
                    rank=item.get("rank", 99),
                    final_verdict=item.get("final_verdict", "revise"),
                    aggregated_score=item.get("aggregated_score", 0.5),
                    reasoning=item.get("reasoning", ""),
                    critic_summaries=item.get("critic_summaries", []),
                ))

        # Update critiqued_ideas verdicts based on judge decisions
        updated_critiques = []
        verdict_map = {v["idea_id"]: v for v in verdicts}
        seen_ids = set()
        for c in critiqued:
            iid = c.get("idea_id", "")
            if iid in seen_ids:
                continue  # skip duplicates from multi-critic
            seen_ids.add(iid)
            jv = verdict_map.get(iid)
            if jv:
                updated = dict(c)
                updated["verdict"] = jv["final_verdict"]
                updated["feasibility_score"] = jv["aggregated_score"]
                updated_critiques.append(updated)
            else:
                updated_critiques.append(c)

        logger.info("Judge: Ranked %d ideas, %d pass", len(verdicts),
                     sum(1 for v in verdicts if v["final_verdict"] == "pass"))
        return {
            "judge_verdicts": verdicts,
            "critiqued_ideas": updated_critiques,
            "current_step": "judge_done",
        }
    except Exception as e:
        logger.error(f"Judge failed: {e}")
        return {"errors": [f"Judge error: {e}"], "current_step": "judge_error"}
