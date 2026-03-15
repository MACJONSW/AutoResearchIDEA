"""Idea Review workflow — pipeline for evaluating user-provided ideas with
parallel critics and judge ranking.

User submits existing research ideas; the system critiques from multiple
dimensions and checks novelty.
"""

from langgraph.graph import END, StateGraph

from app.agents.nodes.feasibility_critic import feasibility_critic_node
from app.agents.nodes.judge import judge_node
from app.agents.nodes.memory_retriever import memory_retriever_node
from app.agents.nodes.novelty_checker import novelty_checker_node
from app.agents.nodes.novelty_critic import novelty_critic_node
from app.agents.state import IdeaGenerationState
from app.agents.workflows import register_workflow


def _inject_input_ideas(state: IdeaGenerationState) -> dict:
    """Validate that input ideas exist for review."""
    input_ideas = state.get("raw_ideas", [])
    if not input_ideas:
        return {"errors": ["No input ideas provided for review"], "current_step": "inject_error"}
    return {"current_step": "ideas_injected"}


def build_idea_review_graph() -> StateGraph:
    """Review: memory → inject → [novelty_critic, feasibility_critic] → judge → novelty_checker → END."""
    graph = StateGraph(IdeaGenerationState)

    graph.add_node("memory_retriever", memory_retriever_node)
    graph.add_node("inject_input_ideas", _inject_input_ideas)
    graph.add_node("novelty_critic", novelty_critic_node)
    graph.add_node("feasibility_critic", feasibility_critic_node)
    graph.add_node("judge", judge_node)
    graph.add_node("novelty_checker", novelty_checker_node)

    graph.set_entry_point("memory_retriever")
    graph.add_edge("memory_retriever", "inject_input_ideas")

    # Parallel critics
    graph.add_edge("inject_input_ideas", "novelty_critic")
    graph.add_edge("inject_input_ideas", "feasibility_critic")
    graph.add_edge("novelty_critic", "judge")
    graph.add_edge("feasibility_critic", "judge")

    graph.add_edge("judge", "novelty_checker")
    graph.add_edge("novelty_checker", END)

    return graph


idea_review_workflow = register_workflow(
    workflow_type="idea_review",
    name="Idea Review",
    description="Submit your own research ideas for multi-dimensional critique "
    "(novelty + feasibility), judge ranking, and novelty verification. "
    "Best for validating ideas you already have.",
    graph=build_idea_review_graph(),
    node_count=5,
    estimated_minutes=2,
)
