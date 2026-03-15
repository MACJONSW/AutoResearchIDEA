"""Backward-compatible graph module.

The actual workflow graphs now live in `app.agents.workflows.*`.
This module re-exports the gap_mining workflow as `idea_generation_workflow`
for backward compatibility with existing code that imports from here.
"""

from app.agents.workflows import get_workflow  # triggers registration of all workflows

# Backward-compatible alias — existing code imports this
idea_generation_workflow = get_workflow("gap_mining")
