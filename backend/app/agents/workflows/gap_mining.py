"""Gap Mining workflow — full pipeline with parallel readers, dual generators,
parallel critics, judge, and revision loop.

This is the most comprehensive workflow, designed for deep domain analysis.
"""

from langgraph.graph import END, StateGraph

from app.agents.nodes.conservative_generator import conservative_generator_node
from app.agents.nodes.evaluation_reader import evaluation_reader_node
from app.agents.nodes.experiment_planner import experiment_planner_node
from app.agents.nodes.feasibility_critic import feasibility_critic_node
from app.agents.nodes.gap_synthesizer import gap_synthesizer_node
from app.agents.nodes.judge import judge_node
from app.agents.nodes.landscape_surveyor import landscape_surveyor_node
from app.agents.nodes.limitation_reader import limitation_reader_node
from app.agents.nodes.memory_retriever import memory_retriever_node
from app.agents.nodes.method_reader import method_reader_node
from app.agents.nodes.novel_generator import novel_generator_node
from app.agents.nodes.novelty_checker import novelty_checker_node
from app.agents.nodes.novelty_critic import novelty_critic_node
from app.agents.nodes.revision_agent import revision_agent_node
from app.agents.state import IdeaGenerationState
from app.agents.workflows import register_workflow


def _merge_ideas(state: IdeaGenerationState) -> dict:
    """Merge conservative + novel ideas into raw_ideas."""
    merged = list(state.get("conservative_ideas", [])) + list(state.get("novel_ideas", []))
    return {"raw_ideas": merged, "current_step": "merge_ideas_done"}


def _should_revise_or_proceed(state: IdeaGenerationState) -> str:
    """After judge: if there are ideas to revise and iteration budget remains, revise."""
    verdicts = state.get("judge_verdicts", [])
    has_revise = any(v.get("final_verdict") == "revise" for v in verdicts)
    if has_revise and state["iteration_count"] < state["max_iterations"]:
        return "revise"
    return "proceed"


def _increment_iteration(state: IdeaGenerationState) -> dict:
    return {"iteration_count": state["iteration_count"] + 1, "current_step": "regenerating"}


def _inject_revised(state: IdeaGenerationState) -> dict:
    """After revision, merge revised ideas back into raw_ideas for re-evaluation."""
    revised = state.get("revised_ideas", [])
    if revised:
        return {"raw_ideas": revised, "current_step": "revised_injected"}
    return {"current_step": "revised_injected"}


def build_gap_mining_graph() -> StateGraph:
    """Enhanced pipeline with parallel execution:

    memory → landscape → [method_reader, limitation_reader, evaluation_reader] (parallel)
    → gap_synthesizer → [conservative_generator, novel_generator] (parallel) → merge_ideas
    → [novelty_critic, feasibility_critic] (parallel) → judge
    → [revision_agent | novelty_checker] → experiment_planner → END
    """
    graph = StateGraph(IdeaGenerationState)

    # Nodes
    graph.add_node("memory_retriever", memory_retriever_node)
    graph.add_node("landscape_surveyor", landscape_surveyor_node)
    graph.add_node("method_reader", method_reader_node)
    graph.add_node("limitation_reader", limitation_reader_node)
    graph.add_node("evaluation_reader", evaluation_reader_node)
    graph.add_node("gap_synthesizer", gap_synthesizer_node)
    graph.add_node("conservative_generator", conservative_generator_node)
    graph.add_node("novel_generator", novel_generator_node)
    graph.add_node("merge_ideas", _merge_ideas)
    graph.add_node("novelty_critic", novelty_critic_node)
    graph.add_node("feasibility_critic", feasibility_critic_node)
    graph.add_node("judge", judge_node)
    graph.add_node("increment_iteration", _increment_iteration)
    graph.add_node("revision_agent", revision_agent_node)
    graph.add_node("inject_revised", _inject_revised)
    graph.add_node("novelty_checker", novelty_checker_node)
    graph.add_node("experiment_planner", experiment_planner_node)

    # Entry
    graph.set_entry_point("memory_retriever")
    graph.add_edge("memory_retriever", "landscape_surveyor")

    # Parallel readers: landscape → [method, limitation, evaluation] → gap_synthesizer
    graph.add_edge("landscape_surveyor", "method_reader")
    graph.add_edge("landscape_surveyor", "limitation_reader")
    graph.add_edge("landscape_surveyor", "evaluation_reader")
    graph.add_edge("method_reader", "gap_synthesizer")
    graph.add_edge("limitation_reader", "gap_synthesizer")
    graph.add_edge("evaluation_reader", "gap_synthesizer")

    # Parallel generators: gap → [conservative, novel] → merge
    graph.add_edge("gap_synthesizer", "conservative_generator")
    graph.add_edge("gap_synthesizer", "novel_generator")
    graph.add_edge("conservative_generator", "merge_ideas")
    graph.add_edge("novel_generator", "merge_ideas")

    # Parallel critics: merge → [novelty_critic, feasibility_critic] → judge
    graph.add_edge("merge_ideas", "novelty_critic")
    graph.add_edge("merge_ideas", "feasibility_critic")
    graph.add_edge("novelty_critic", "judge")
    graph.add_edge("feasibility_critic", "judge")

    # After judge: revise or proceed to novelty check
    graph.add_conditional_edges(
        "judge",
        _should_revise_or_proceed,
        {"revise": "increment_iteration", "proceed": "novelty_checker"},
    )
    graph.add_edge("increment_iteration", "revision_agent")
    graph.add_edge("revision_agent", "inject_revised")
    graph.add_edge("inject_revised", "novelty_critic")

    graph.add_edge("novelty_checker", "experiment_planner")
    graph.add_edge("experiment_planner", END)

    return graph


gap_mining_workflow = register_workflow(
    workflow_type="gap_mining",
    name="Gap Mining",
    description="Deep domain analysis with parallel readers (method + limitation + evaluation), "
    "dual generators (conservative + novel), parallel critics (novelty + feasibility), "
    "judge ranking, optional revision loop, novelty verification, and experiment planning. "
    "Best for thorough exploration of a research area.",
    graph=build_gap_mining_graph(),
    node_count=16,
    estimated_minutes=10,
)
