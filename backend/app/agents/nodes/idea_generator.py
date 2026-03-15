"""Idea Generator Agent — generates research ideas from gaps, methods, and landscape.

Enhanced with ARIS idea-creator patterns: contribution types, risk levels,
and explicit rejection of "apply X to Y" ideas.
"""

import logging
import uuid

from app.agents.state import IdeaGenerationState, RawIdea
from app.agents.utils import extract_json
from app.llm_gateway.client import llm_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a senior ML researcher brainstorming research ideas. Given research gaps, methods, evidence, and a landscape map, generate concrete and original research ideas.

For each idea, provide:
- title: A concise, descriptive title
- problem_statement: What problem does this idea address? (core hypothesis — what you expect to find and why)
- proposed_method: How would you approach solving it? (minimum viable experiment — cheapest way to test)
- novelty_analysis: Why is this novel compared to existing work?
- related_gaps: Which gap IDs does this address?
- inspiration_sources: Which papers or methods inspired this?
- contribution_type: One of "empirical" (new finding), "method" (new technique), "theory" (theoretical result), "diagnostic" (understanding/analysis)
- risk_level: One of "low" (likely works), "medium" (50-50), "high" (speculative but high potential)
- estimated_effort: One of "days", "weeks", "months"

CRITICAL RULES:
- "Apply X to Y" is the LOWEST form of research idea. Push for deeper questions: WHY would X work for Y? What surprising insight emerges?
- A good idea is one where the answer matters REGARDLESS of whether the result is positive or negative. Both are publishable.
- Prioritize ideas that are testable with moderate compute (single GPU or small cluster).
- Generate ideas across different risk/reward profiles: conservative (low risk, incremental), balanced (moderate risk, clear contribution), and novel (high risk, potentially transformative).
- Each idea must be differentiated from the papers in the landscape.

You MUST output ONLY a valid JSON array. No extra text, no markdown fencing."""


async def idea_generator_node(state: IdeaGenerationState) -> dict:
    """Generate research ideas based on identified gaps and landscape."""
    logger.info("Idea Generator: Creating ideas from %d gaps", len(state["gaps"]))

    gaps_summary = "\n".join(
        f"- Gap {g['gap_id']} ({g['gap_type']}, {g['importance']}): {g['description']}"
        for g in state["gaps"]
    )

    methods_summary = "\n".join(
        f"- {m['method_name']}: {m['description'][:150]}"
        for m in state["methods"]
    )

    evidence_summary = "\n".join(
        f"- [{e['evidence_type']}]: {e['description'][:150]}"
        for e in state["evidence"][:10]
    )

    # Include landscape context if available
    landscape = state.get("landscape_map")
    landscape_text = ""
    if landscape:
        if landscape.get("sub_directions"):
            landscape_text += "## Research Landscape Sub-directions:\n"
            for sd in landscape["sub_directions"][:5]:
                landscape_text += f"- {sd.get('name', 'Unknown')}: {sd.get('summary', '')[:200]}\n"
        if landscape.get("gaps_identified"):
            landscape_text += "\n## Landscape Gaps (from literature survey):\n"
            for gap in landscape["gaps_identified"][:5]:
                landscape_text += f"- {gap}\n"
        if landscape.get("open_problems"):
            landscape_text += "\n## Open Problems:\n"
            for prob in landscape["open_problems"][:5]:
                landscape_text += f"- {prob}\n"

    # Include memory context (from previous runs)
    memories = state.get("retrieved_memories", [])
    memory_text = ""
    if memories:
        dead_ends = [m for m in memories if m.get("type") == "dead_end"]
        past_ideas = [m for m in memories if m.get("type") == "idea"]
        critic_mems = [m for m in memories if m.get("type") == "critic"]
        preferences = [m for m in memories if m.get("type") == "preference"]

        if dead_ends:
            memory_text += "## Previously Rejected Ideas (AVOID REPEATING):\n"
            for de in dead_ends[:5]:
                c = de.get("content", {})
                memory_text += f"- '{c.get('title', '')}': {c.get('reason', '')[:150]}\n"
            memory_text += "\n"

        if past_ideas:
            memory_text += "## Previously Successful Ideas (build on these patterns):\n"
            for pi in past_ideas[:5]:
                c = pi.get("content", {})
                memory_text += (
                    f"- '{c.get('title', '')}' ({c.get('contribution_type', '')})"
                    f" — feasibility: {c.get('feasibility_score', 'N/A')}\n"
                )
            memory_text += "\n"

        if critic_mems:
            memory_text += "## Common Weaknesses from Past Reviews (avoid these):\n"
            for cm in critic_mems[:3]:
                c = cm.get("content", {})
                for w in c.get("common_weaknesses", [])[:3]:
                    memory_text += f"- {w}\n"
            memory_text += "\n"

        if preferences:
            memory_text += "## User Preferences:\n"
            for pref in preferences[:3]:
                c = pref.get("content", {})
                memory_text += f"- {c}\n"
            memory_text += "\n"

    try:
        user_content = ""
        if memory_text:
            user_content += f"{memory_text}\n"
        user_content += f"## Research Gaps:\n{gaps_summary}\n\n"
        user_content += f"## Available Methods:\n{methods_summary}\n\n"
        user_content += f"## Key Evidence:\n{evidence_summary}\n\n"
        if landscape_text:
            user_content += f"{landscape_text}\n\n"
        user_content += (
            "Generate 8-12 diverse research ideas that address these gaps. "
            "Include a mix of conservative, balanced, and novel approaches. "
            "Remember: 'apply X to Y' is NOT acceptable unless it reveals genuinely surprising insights."
        )

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]
        response = await llm_client.generate(
            agent_name="idea_generator",
            messages=messages,
        )

        ideas = []
        parsed = extract_json(response.content)
        if isinstance(parsed, list):
            for idea in parsed:
                ideas.append(
                    RawIdea(
                        idea_id=str(uuid.uuid4())[:8],
                        title=idea.get("title", "Untitled Idea"),
                        problem_statement=idea.get("problem_statement", ""),
                        proposed_method=idea.get("proposed_method", ""),
                        novelty_analysis=idea.get("novelty_analysis", ""),
                        related_gaps=idea.get("related_gaps", []),
                        inspiration_sources=idea.get("inspiration_sources", []),
                        contribution_type=idea.get("contribution_type", "empirical"),
                        risk_level=idea.get("risk_level", "medium"),
                        estimated_effort=idea.get("estimated_effort", "weeks"),
                    )
                )
        else:
            ideas.append(
                RawIdea(
                    idea_id=str(uuid.uuid4())[:8],
                    title="Generated Idea",
                    problem_statement=response.content[:500],
                    proposed_method="",
                    novelty_analysis="",
                    related_gaps=[],
                    inspiration_sources=[],
                    contribution_type="empirical",
                    risk_level="medium",
                    estimated_effort="weeks",
                )
            )

        logger.info("Idea Generator: Created %d ideas", len(ideas))
        return {"raw_ideas": ideas, "current_step": "idea_generator_done"}

    except Exception as e:
        logger.error(f"Idea Generator failed: {e}")
        return {"errors": [f"Idea Generator error: {e}"], "current_step": "idea_generator_error"}
