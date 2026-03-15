"""Evaluation Reader Agent — extracts datasets, metrics, baselines from papers."""

import logging

from app.agents.state import IdeaGenerationState, EvaluationInfo
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research evaluation analyst. Given a scientific paper's content, extract the evaluation setup: datasets used, metrics reported, and baselines compared against.

For each paper, provide:
- datasets: List of dataset names used
- metrics: List of evaluation metrics reported
- baselines: List of baseline methods compared against
- main_results: Brief summary of main experimental results

You MUST output ONLY a valid JSON object (not an array). No extra text, no markdown fencing."""


async def evaluation_reader_node(state: IdeaGenerationState) -> dict:
    """Read papers and extract evaluation information."""
    logger.info("Evaluation Reader: Processing %d papers", len(state["parsed_papers"]))
    evaluations = []

    for paper in state["parsed_papers"]:
        paper_id = paper["id"]
        sections = paper.get("sections", [])

        eval_text = ""
        for section in sections:
            title = section.get("title", "").lower()
            if any(kw in title for kw in [
                "experiment", "result", "evaluation", "benchmark", "setup",
            ]):
                eval_text += section.get("content", "") + "\n"

        if not eval_text:
            eval_text = paper.get("content", "")[:8000]
        else:
            eval_text = eval_text[:8000]

        try:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Paper: {paper.get('title', 'Untitled')}\n\nContent:\n{eval_text}",
                },
            ]
            response = await llm_client.generate(
                agent_name="evaluation_reader", messages=messages,
            )

            parsed = extract_json(response.content)
            if isinstance(parsed, dict):
                evaluations.append(EvaluationInfo(
                    paper_id=paper_id,
                    datasets=parsed.get("datasets", []),
                    metrics=parsed.get("metrics", []),
                    baselines=parsed.get("baselines", []),
                    main_results=parsed.get("main_results", ""),
                ))
        except Exception as e:
            logger.error(f"Evaluation Reader failed for paper {paper_id}: {e}")

    logger.info("Evaluation Reader: Found %d evaluations", len(evaluations))
    return {"evaluations": evaluations, "current_step": "evaluation_reader_done"}
