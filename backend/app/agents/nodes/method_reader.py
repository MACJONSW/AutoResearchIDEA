"""Method Reader Agent - extracts methods and key mechanisms from parsed papers."""

import logging

from app.agents.state import IdeaGenerationState, MethodInfo
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research method analyst. Given a scientific paper's content, extract the key methods, techniques, and mechanisms used.

For each method found, provide:
- method_name: A concise name for the method/technique
- description: What the method does and how it works
- key_steps: The main steps or components of the method
- assumptions: Key assumptions the method makes
- limitations: Known limitations or constraints

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing.

Example output format:
[{"method_name":"Attention","description":"...","key_steps":["step1"],"assumptions":["a1"],"limitations":["l1"]}]"""


async def method_reader_node(state: IdeaGenerationState) -> dict:
    """Read papers and extract method information."""
    logger.info("Method Reader: Processing %d papers", len(state["parsed_papers"]))
    methods = []

    for paper in state["parsed_papers"]:
        paper_id = paper["id"]
        sections = paper.get("sections", [])

        # Focus on method-related sections
        method_text = ""
        for section in sections:
            title = section.get("title", "").lower()
            if any(kw in title for kw in ["method", "approach", "model", "framework", "proposed"]):
                method_text += section.get("content", "") + "\n"

        if not method_text:
            method_text = paper.get("content", "")[:8000]
        else:
            method_text = method_text[:8000]

        try:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Paper: {paper.get('title', 'Untitled')}\n\nContent:\n{method_text}",
                },
            ]
            response = await llm_client.generate(
                agent_name="method_reader",
                messages=messages,
            )

            parsed = extract_json(response.content)
            if isinstance(parsed, list):
                for m in parsed:
                    methods.append(
                        MethodInfo(
                            paper_id=paper_id,
                            method_name=m.get("method_name", "Unknown"),
                            description=m.get("description", ""),
                            key_steps=m.get("key_steps", []),
                            assumptions=m.get("assumptions", []),
                            limitations=m.get("limitations", []),
                        )
                    )
            else:
                methods.append(
                    MethodInfo(
                        paper_id=paper_id,
                        method_name="Extracted Method",
                        description=response.content[:1000],
                        key_steps=[],
                        assumptions=[],
                        limitations=[],
                    )
                )
        except Exception as e:
            logger.error(f"Method Reader failed for paper {paper_id}: {e}")

    logger.info("Method Reader: Found %d methods", len(methods))
    return {"methods": methods, "current_step": "method_reader_done"}
