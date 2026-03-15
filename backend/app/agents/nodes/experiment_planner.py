"""Experiment Planner Agent - generates minimal experiment plans for passed ideas."""

import logging

from app.agents.state import ExperimentPlan, IdeaGenerationState
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research experiment planner. For each approved research idea, design a minimal viable experiment plan.

For each plan, provide:
- title: The experiment title
- idea_id: Which idea this plan is for
- datasets: Recommended datasets to use
- baselines: Methods to compare against
- metrics: Evaluation metrics
- steps: Step-by-step experiment procedure
- expected_outcomes: What results would validate the idea
- estimated_effort: Rough estimate ("1 week", "2 weeks", "1 month", etc.)

Focus on the MINIMUM viable experiment - the simplest way to test if the core hypothesis holds.

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def experiment_planner_node(state: IdeaGenerationState) -> dict:
    """Generate experiment plans for ideas that passed critique."""
    passed_ideas = [
        idea
        for idea in state["critiqued_ideas"]
        if idea.get("verdict") in ("pass", "revise")
    ]

    if not passed_ideas:
        logger.info("Experiment Planner: No ideas passed critique")
        return {"experiment_plans": [], "current_step": "experiment_planner_done"}

    logger.info("Experiment Planner: Planning for %d ideas", len(passed_ideas))

    ideas_text = "\n\n".join(
        f"### {idea['title']}\n"
        f"Problem: {idea['problem_statement']}\n"
        f"Method: {idea['proposed_method']}\n"
        f"Feasibility: {idea.get('feasibility_score', 'N/A')}\n"
        f"Suggestions: {', '.join(idea.get('suggestions', []))}"
        for idea in passed_ideas
    )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## Approved Ideas:\n{ideas_text}\n\n"
                    "Create minimal experiment plans for each idea. "
                    "Focus on the fastest path to validating the core hypothesis."
                ),
            },
        ]
        response = await llm_client.generate(
            agent_name="experiment_planner",
            messages=messages,
        )

        plans = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for p in parsed:
                plans.append(
                    ExperimentPlan(
                        idea_id=p.get("idea_id", ""),
                        title=p.get("title", "Experiment Plan"),
                        datasets=p.get("datasets", []),
                        baselines=p.get("baselines", []),
                        metrics=p.get("metrics", []),
                        steps=p.get("steps", []),
                        expected_outcomes=p.get("expected_outcomes", ""),
                        estimated_effort=p.get("estimated_effort", "2 weeks"),
                    )
                )
        else:
            for idea in passed_ideas:
                plans.append(
                    ExperimentPlan(
                        idea_id=idea["idea_id"],
                        title=f"Plan for: {idea['title']}",
                        datasets=[],
                        baselines=[],
                        metrics=[],
                        steps=["Define experiment setup", "Implement baseline", "Run experiments"],
                        expected_outcomes="TBD",
                        estimated_effort="2 weeks",
                    )
                )

        logger.info("Experiment Planner: Created %d plans", len(plans))
        return {"experiment_plans": plans, "current_step": "experiment_planner_done"}

    except Exception as e:
        logger.error(f"Experiment Planner failed: {e}")
        return {
            "errors": [f"Experiment Planner error: {e}"],
            "current_step": "experiment_planner_error",
        }
