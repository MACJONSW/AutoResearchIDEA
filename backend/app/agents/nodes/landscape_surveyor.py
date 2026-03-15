"""Landscape Surveyor Agent — searches arXiv + analyzes local papers to map the research landscape.

Inspired by ARIS idea-creator Phase 1: identifies sub-directions, gaps, contradictions,
untested assumptions, and open problems in the field.
"""

import logging

from app.agents.state import IdeaGenerationState, LandscapeMap
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client
from app.tools.arxiv import search_arxiv

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research landscape analyst. Given titles and abstracts from both local papers and arXiv search results, produce a structured landscape map of the research area.

Your analysis must include:
1. sub_directions: Group papers by sub-direction/approach. Each group has a name, list of paper titles, and brief summary.
2. gaps_identified: Specific research gaps you identify, including:
   - Methods that work in domain A but haven't been tried in domain B
   - Contradictory findings between papers
   - Assumptions everyone makes but nobody has tested
   - Scaling regimes that haven't been explored
3. open_problems: Open research questions explicitly stated or implied across multiple papers.
4. key_terms: 5-10 key technical terms that define this research area.

You MUST output ONLY a valid JSON object with these four fields. No extra text, no markdown fencing.

Example:
{"sub_directions":[{"name":"Attention Efficiency","papers":["Paper A","Paper B"],"summary":"..."}],"gaps_identified":["No work combines X with Y","Conflicting results on Z between Paper A and Paper C"],"open_problems":["How to scale X beyond 1B parameters"],"key_terms":["attention","transformer","efficiency"]}"""


async def landscape_surveyor_node(state: IdeaGenerationState) -> dict:
    """Survey the research landscape using local papers + arXiv search."""
    logger.info("Landscape Surveyor: Analyzing %d local papers", len(state["parsed_papers"]))

    # Step 1: Extract key terms from local papers for arXiv search
    paper_titles = [p.get("title", "") for p in state["parsed_papers"]]
    paper_abstracts = []
    for p in state["parsed_papers"]:
        sections = p.get("sections", [])
        abstract = ""
        for s in sections:
            if "abstract" in s.get("title", "").lower():
                abstract = s.get("content", "")[:500]
                break
        if not abstract:
            abstract = p.get("content", "")[:500]
        paper_abstracts.append(abstract)

    # Build search queries from paper titles/content
    title_text = " ".join(paper_titles)
    # Use first paper's title keywords as primary query
    primary_query = paper_titles[0] if paper_titles else "machine learning"

    # Step 2: Search arXiv with multiple query variations
    all_arxiv_results = []
    queries = _generate_search_queries(paper_titles, paper_abstracts)
    for query in queries[:5]:
        results = await search_arxiv(query, max_results=5)
        for r in results:
            # Deduplicate by arXiv ID
            if not any(existing["id"] == r["id"] for existing in all_arxiv_results):
                all_arxiv_results.append(r)

    logger.info("Landscape Surveyor: Found %d unique arXiv papers", len(all_arxiv_results))

    # Step 3: Build context for LLM
    local_papers_text = "\n".join(
        f"[LOCAL] {title}: {abstract[:300]}"
        for title, abstract in zip(paper_titles, paper_abstracts)
    )

    arxiv_papers_text = "\n".join(
        f"[arXiv {r['id']}, {r['published']}] {r['title']}: {r['abstract'][:300]}"
        for r in all_arxiv_results[:20]  # Limit to 20 most relevant
    )

    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"## Local Papers (user's collection):\n{local_papers_text}\n\n"
                    f"## Recent arXiv Papers:\n{arxiv_papers_text}\n\n"
                    "Analyze this research area. Identify sub-directions, gaps, "
                    "contradictions, untested assumptions, and open problems."
                ),
            },
        ]
        response = await llm_client.generate(
            agent_name="landscape_surveyor",
            messages=messages,
        )

        parsed = extract_json(response.content)
        if isinstance(parsed, dict):
            landscape = LandscapeMap(
                sub_directions=parsed.get("sub_directions", []),
                gaps_identified=parsed.get("gaps_identified", []),
                open_problems=parsed.get("open_problems", []),
                key_terms=parsed.get("key_terms", []),
                arxiv_papers=all_arxiv_results,
            )
        else:
            landscape = LandscapeMap(
                sub_directions=[],
                gaps_identified=[],
                open_problems=[],
                key_terms=[],
                arxiv_papers=all_arxiv_results,
            )

        logger.info(
            "Landscape Surveyor: %d sub-directions, %d gaps, %d open problems",
            len(landscape["sub_directions"]),
            len(landscape["gaps_identified"]),
            len(landscape["open_problems"]),
        )
        return {"landscape_map": landscape, "current_step": "landscape_surveyor_done"}

    except Exception as e:
        logger.error(f"Landscape Surveyor failed: {e}")
        return {
            "landscape_map": LandscapeMap(
                sub_directions=[], gaps_identified=[], open_problems=[],
                key_terms=[], arxiv_papers=all_arxiv_results,
            ),
            "errors": [f"Landscape Surveyor error: {e}"],
            "current_step": "landscape_surveyor_done",
        }


def _generate_search_queries(titles: list[str], abstracts: list[str]) -> list[str]:
    """Generate diverse search queries from paper titles and abstracts."""
    queries = []
    # Use raw titles (truncated)
    for title in titles[:3]:
        if title:
            queries.append(title[:100])
    # Combine keywords from multiple titles
    if len(titles) >= 2:
        words = set()
        for t in titles:
            words.update(w.lower() for w in t.split() if len(w) > 3)
        if words:
            # Pick most common meaningful words
            queries.append(" ".join(list(words)[:6]))
    # Use abstract content
    for abstract in abstracts[:2]:
        if abstract and len(abstract) > 50:
            queries.append(abstract[:80])
    return queries[:5] if queries else ["machine learning research"]
