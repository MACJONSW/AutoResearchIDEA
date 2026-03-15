"""Limitation Reader Agent — extracts limitations, discussion, and future work from papers."""

import logging

from app.agents.state import IdeaGenerationState, LimitationInfo
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research limitation analyst. Given a scientific paper's content, extract the limitations, caveats, and future work directions mentioned by the authors.

For each limitation found, provide:
- limitation: A concise description of the limitation
- context: Where in the paper it was mentioned (discussion, conclusion, limitations section, etc.)
- severity: "major" (fundamental issue) or "minor" (acknowledged but not critical)

Focus on:
- Explicit limitations sections
- Discussion/conclusion sections where authors acknowledge weaknesses
- Future work suggestions (these imply current limitations)
- Assumptions that may not hold

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def limitation_reader_node(state: IdeaGenerationState) -> dict:
    """Read papers and extract limitation information."""
    logger.info("Limitation Reader: Processing %d papers", len(state["parsed_papers"]))
    limitations = []

    for paper in state["parsed_papers"]:
        paper_id = paper["id"]
        sections = paper.get("sections", [])

        limit_text = ""
        for section in sections:
            title = section.get("title", "").lower()
            if any(kw in title for kw in [
                "limitation", "discussion", "conclusion", "future", "caveat",
            ]):
                limit_text += section.get("content", "") + "\n"

        if not limit_text:
            limit_text = paper.get("content", "")[-4000:]
        else:
            limit_text = limit_text[:6000]

        try:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Paper: {paper.get('title', 'Untitled')}\n\nContent:\n{limit_text}",
                },
            ]
            response = await llm_client.generate(
                agent_name="limitation_reader", messages=messages,
            )

            parsed = extract_json(response.content)
            if isinstance(parsed, list):
                for item in parsed:
                    limitations.append(LimitationInfo(
                        paper_id=paper_id,
                        limitation=item.get("limitation", ""),
                        context=item.get("context", "unknown"),
                        severity=item.get("severity", "minor"),
                    ))
        except Exception as e:
            logger.error(f"Limitation Reader failed for paper {paper_id}: {e}")

    logger.info("Limitation Reader: Found %d limitations", len(limitations))
    return {"limitations": limitations, "current_step": "limitation_reader_done"}
