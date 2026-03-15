"""Gap Synthesizer Agent - identifies research gaps from methods and evidence."""

import logging
import uuid

from app.agents.state import GapInfo, IdeaGenerationState
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research gap analyst. Given methods and evidence extracted from scientific papers, identify research gaps, unresolved problems, and opportunities.

For each gap, provide:
- description: Clear description of the research gap
- gap_type: One of "methodological", "empirical", "theoretical"
- importance: "high", "medium", or "low"
- related_methods: List of method names related to this gap
- source_papers: Paper IDs where this gap is evident

Focus on:
1. Limitations explicitly mentioned by authors
2. Conflicting results between papers
3. Missing experiments or evaluations
4. Strong assumptions that could be relaxed
5. Opportunities for combining complementary approaches

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def gap_synthesizer_node(state: IdeaGenerationState) -> dict:
    """Synthesize research gaps from extracted methods and evidence."""
    logger.info("Gap Synthesizer: Analyzing methods and evidence")

    methods_summary = "\n".join(
        f"- {m['method_name']} (paper {m['paper_id']}): {m['description'][:200]}. "
        f"Limitations: {', '.join(m.get('limitations', []))}"
        for m in state["methods"]
    )

    evidence_summary = "\n".join(
        f"- [{e['evidence_type']}] (paper {e['paper_id']}): {e['description'][:200]} "
        f"(strength: {e['strength']})"
        for e in state["evidence"]
    )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## Extracted Methods:\n{methods_summary}\n\n"
                    f"## Extracted Evidence:\n{evidence_summary}\n\n"
                    "Identify 3-5 research gaps based on the above analysis."
                ),
            },
        ]
        response = await llm_client.generate(
            agent_name="gap_synthesizer",
            messages=messages,
        )

        gaps = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for g in parsed:
                gaps.append(
                    GapInfo(
                        gap_id=str(uuid.uuid4())[:8],
                        description=g.get("description", ""),
                        source_papers=g.get("source_papers", []),
                        gap_type=g.get("gap_type", "methodological"),
                        importance=g.get("importance", "medium"),
                        related_methods=g.get("related_methods", []),
                    )
                )
        else:
            gaps.append(
                GapInfo(
                    gap_id=str(uuid.uuid4())[:8],
                    description=response.content[:1000],
                    source_papers=[p["id"] for p in state["parsed_papers"]],
                    gap_type="methodological",
                    importance="medium",
                    related_methods=[],
                )
            )

        logger.info("Gap Synthesizer: Found %d gaps", len(gaps))
        return {"gaps": gaps, "current_step": "gap_synthesizer_done"}

    except Exception as e:
        logger.error(f"Gap Synthesizer failed: {e}")
        return {"errors": [f"Gap Synthesizer error: {e}"], "current_step": "gap_synthesizer_error"}
