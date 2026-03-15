import logging

from langgraph.graph import END, StateGraph

from app.agents.nodes.method_reader import method_reader_node
from app.agents.nodes.evidence_reader import evidence_reader_node
from app.agents.nodes.gap_synthesizer import gap_synthesizer_node
from app.agents.nodes.idea_generator import idea_generator_node
from app.agents.nodes.critic import critic_node
from app.agents.nodes.experiment_planner import experiment_planner_node
from app.agents.state import IdeaGenerationState

logger = logging.getLogger(__name__)


def should_regenerate(state: IdeaGenerationState) -> str:
    """Decide whether to regenerate ideas based on critic feedback."""
    if state["iteration_count"] >= state["max_iterations"]:
        logger.info("Max iterations reached, proceeding to experiment planning")
        return "plan_experiments"

    # Check if any ideas need revision and we haven't hit max iterations
    needs_revision = any(
        idea.get("verdict") == "revise" for idea in state.get("critiqued_ideas", [])
    )
    has_passed = any(
        idea.get("verdict") == "pass" for idea in state.get("critiqued_ideas", [])
    )

    if needs_revision and not has_passed:
        logger.info("All ideas need revision, regenerating")
        return "regenerate"

    return "plan_experiments"


def increment_iteration(state: IdeaGenerationState) -> dict:
    return {
        "iteration_count": state["iteration_count"] + 1,
        "current_step": "regenerating",
    }


def build_idea_generation_graph() -> StateGraph:
    """Build the LangGraph workflow for idea generation.

    Flow:
        START → method_reader → evidence_reader → gap_synthesizer
              → idea_generator → critic → [regenerate | plan_experiments] → END
    """
    graph = StateGraph(IdeaGenerationState)

    # Add nodes
    graph.add_node("method_reader", method_reader_node)
    graph.add_node("evidence_reader", evidence_reader_node)
    graph.add_node("gap_synthesizer", gap_synthesizer_node)
    graph.add_node("idea_generator", idea_generator_node)
    graph.add_node("critic", critic_node)
    graph.add_node("increment_iteration", increment_iteration)
    graph.add_node("experiment_planner", experiment_planner_node)

    # Define edges
    graph.set_entry_point("method_reader")
    graph.add_edge("method_reader", "evidence_reader")
    graph.add_edge("evidence_reader", "gap_synthesizer")
    graph.add_edge("gap_synthesizer", "idea_generator")
    graph.add_edge("idea_generator", "critic")

    # Conditional: after critic, either regenerate or plan experiments
    graph.add_conditional_edges(
        "critic",
        should_regenerate,
        {
            "regenerate": "increment_iteration",
            "plan_experiments": "experiment_planner",
        },
    )
    graph.add_edge("increment_iteration", "idea_generator")
    graph.add_edge("experiment_planner", END)

    return graph


# Compiled graph singleton
idea_generation_workflow = build_idea_generation_graph().compile()
