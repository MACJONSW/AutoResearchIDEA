"""Evidence Reader Agent - extracts evidence, results, and findings from papers."""

import logging

from app.agents.state import EvidenceInfo, IdeaGenerationState
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research evidence analyst. Given a scientific paper's content, extract key evidence including experimental results, figures, tables, claims, and failure cases.

For each piece of evidence, provide:
- evidence_type: One of "result", "figure", "table", "claim", "failure_case"
- description: What the evidence shows or claims
- strength: "strong", "moderate", or "weak"
- limitations: Any caveats or limitations of this evidence

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing.

Example output format:
[{"evidence_type":"result","description":"...","strength":"strong","limitations":["l1"]}]"""


async def evidence_reader_node(state: IdeaGenerationState) -> dict:
    """Read papers and extract evidence."""
    logger.info("Evidence Reader: Processing %d papers", len(state["parsed_papers"]))
    evidence = []

    for paper in state["parsed_papers"]:
        paper_id = paper["id"]
        sections = paper.get("sections", [])

        # Focus on results/experiments sections
        evidence_text = ""
        for section in sections:
            title = section.get("title", "").lower()
            if any(kw in title for kw in ["result", "experiment", "evaluation", "ablation", "discussion"]):
                evidence_text += section.get("content", "") + "\n"

        if not evidence_text:
            evidence_text = paper.get("content", "")[-6000:]

        try:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Paper: {paper.get('title', 'Untitled')}\n\nContent:\n{evidence_text[:8000]}",
                },
            ]
            response = await llm_client.generate(
                agent_name="evidence_reader",
                messages=messages,
            )

            parsed = extract_json(response.content)
            if isinstance(parsed, list):
                for e in parsed:
                    evidence.append(
                        EvidenceInfo(
                            paper_id=paper_id,
                            evidence_type=e.get("evidence_type", "claim"),
                            description=e.get("description", ""),
                            strength=e.get("strength", "moderate"),
                            limitations=e.get("limitations", []),
                        )
                    )
            else:
                evidence.append(
                    EvidenceInfo(
                        paper_id=paper_id,
                        evidence_type="claim",
                        description=response.content[:1000],
                        strength="moderate",
                        limitations=[],
                    )
                )
        except Exception as e:
            logger.error(f"Evidence Reader failed for paper {paper_id}: {e}")

    logger.info("Evidence Reader: Found %d evidence items", len(evidence))
    return {"evidence": evidence, "current_step": "evidence_reader_done"}
