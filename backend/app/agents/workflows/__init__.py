"""Workflow registry — maps workflow_type to compiled LangGraph workflows."""

from dataclasses import dataclass

from langgraph.graph import StateGraph


@dataclass
class WorkflowInfo:
    workflow_type: str
    name: str
    description: str
    node_count: int
    estimated_minutes: int


WORKFLOW_REGISTRY: dict[str, dict] = {}


def register_workflow(
    workflow_type: str,
    name: str,
    description: str,
    graph: StateGraph,
    node_count: int = 0,
    estimated_minutes: int = 5,
):
    compiled = graph.compile()
    WORKFLOW_REGISTRY[workflow_type] = {
        "info": WorkflowInfo(
            workflow_type=workflow_type,
            name=name,
            description=description,
            node_count=node_count,
            estimated_minutes=estimated_minutes,
        ),
        "workflow": compiled,
    }
    return compiled


def get_workflow(workflow_type: str):
    entry = WORKFLOW_REGISTRY.get(workflow_type)
    if not entry:
        raise ValueError(f"Unknown workflow_type: {workflow_type}")
    return entry["workflow"]


def list_workflows() -> list[WorkflowInfo]:
    return [entry["info"] for entry in WORKFLOW_REGISTRY.values()]


# Import workflow modules to trigger registration
from app.agents.workflows import gap_mining, fast_scan, idea_review  # noqa: E402, F401
