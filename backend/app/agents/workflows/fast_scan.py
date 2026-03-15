"""Fast Scan workflow — simplified pipeline with conservative generator + feasibility critic.

Quick iteration for getting actionable research directions fast.
"""

from langgraph.graph import END, StateGraph

from app.agents.nodes.conservative_generator import conservative_generator_node
from app.agents.nodes.evidence_reader import evidence_reader_node
from app.agents.nodes.experiment_planner import experiment_planner_node
from app.agents.nodes.feasibility_critic import feasibility_critic_node
from app.agents.nodes.gap_synthesizer import gap_synthesizer_node
from app.agents.nodes.judge import judge_node
from app.agents.nodes.memory_retriever import memory_retriever_node
from app.agents.nodes.method_reader import method_reader_node
from app.agents.state import IdeaGenerationState
from app.agents.workflows import register_workflow


def _conservative_to_raw(state: IdeaGenerationState) -> dict:
    """Move conservative_ideas to raw_ideas for critic consumption."""
    return {"raw_ideas": list(state.get("conservative_ideas", [])), "current_step": "ideas_ready"}


def build_fast_scan_graph() -> StateGraph:
    """Simplified: memory → readers → gap → conservative_generator → feasibility_critic
    → judge → experiment_planner → END."""
    graph = StateGraph(IdeaGenerationState)

    graph.add_node("memory_retriever", memory_retriever_node)
    graph.add_node("method_reader", method_reader_node)
    graph.add_node("evidence_reader", evidence_reader_node)
    graph.add_node("gap_synthesizer", gap_synthesizer_node)
    graph.add_node("conservative_generator", conservative_generator_node)
    graph.add_node("prepare_ideas", _conservative_to_raw)
    graph.add_node("feasibility_critic", feasibility_critic_node)
    graph.add_node("judge", judge_node)
    graph.add_node("experiment_planner", experiment_planner_node)

    graph.set_entry_point("memory_retriever")
    graph.add_edge("memory_retriever", "method_reader")
    graph.add_edge("method_reader", "evidence_reader")
    graph.add_edge("evidence_reader", "gap_synthesizer")
    graph.add_edge("gap_synthesizer", "conservative_generator")
    graph.add_edge("conservative_generator", "prepare_ideas")
    graph.add_edge("prepare_ideas", "feasibility_critic")
    graph.add_edge("feasibility_critic", "judge")
    graph.add_edge("judge", "experiment_planner")
    graph.add_edge("experiment_planner", END)

    return graph


fast_scan_workflow = register_workflow(
    workflow_type="fast_scan",
    name="Fast Scan",
    description="Quick idea generation: reads methods + evidence, identifies gaps, "
    "generates conservative ideas, runs feasibility review + judge ranking, "
    "and plans experiments. No landscape survey or novelty check. Best for rapid iteration.",
    graph=build_fast_scan_graph(),
    node_count=9,
    estimated_minutes=4,
)
