"""Utility functions for Agent nodes."""

import json
import logging
import re

logger = logging.getLogger(__name__)


def extract_json(text: str) -> list | dict | None:
    """Extract JSON from LLM response, handling thinking tags and markdown fencing.

    Handles:
    - <think>...</think> blocks (qwen thinking mode)
    - ```json ... ``` markdown fences
    - Raw JSON arrays/objects
    """
    # Remove <think>...</think> blocks
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try extracting from markdown code fence
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if fence_match:
        try:
            return json.loads(fence_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Try finding first [ ... ] or { ... } block
    for pattern in [r"\[.*\]", r"\{.*\}"]:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

    logger.warning(f"Failed to extract JSON from response (length={len(text)})")
    return None
