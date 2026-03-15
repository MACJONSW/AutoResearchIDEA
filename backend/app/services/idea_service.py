import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import idea_generation_workflow
from app.agents.state import IdeaGenerationState
from app.llm_gateway.client import llm_client
from app.models.cards import (
    CriticResultModel,
    ExperimentPlanModel,
    GapCardModel,
    MechanismCardModel,
)
from app.models.idea import Idea, IdeaStatus
from app.models.paper import Paper
from app.models.run import Run, RunStatus
from app.services.run_events import run_event_bus

logger = logging.getLogger(__name__)


class IdeaService:
    async def start_run(
        self, db: AsyncSession, project_id: str, paper_ids: list[str], config: dict | None = None
    ) -> Run:
        run = Run(
            project_id=project_id,
            paper_ids=paper_ids,
            status=RunStatus.pending,
            config=config,
        )
        db.add(run)
        await db.commit()
        await db.refresh(run)

        # Start the workflow in the background
        asyncio.create_task(self._execute_run(run.id, project_id, paper_ids))
        return run

    async def _execute_run(self, run_id: str, project_id: str, paper_ids: list[str]):
        from app.database import async_session

        async with async_session() as db:
            try:
                # Update run status to running
                run = await db.get(Run, run_id)
                if not run:
                    return
                run.status = RunStatus.running
                run.started_at = datetime.now(timezone.utc)
                await db.commit()

                # Initialize LLM client
                await llm_client.initialize(db)

                # Load paper contents
                parsed_papers = []
                for pid in paper_ids:
                    paper = await db.get(Paper, pid)
                    if paper and paper.parsed_content:
                        parsed_papers.append({
                            "id": paper.id,
                            "title": paper.title,
                            "content": paper.parsed_content.get("full_text", ""),
                            "sections": paper.parsed_content.get("sections", []),
                        })

                if not parsed_papers:
                    run.status = RunStatus.failed
                    run.result_summary = {"error": "No parsed papers available"}
                    await db.commit()
                    await run_event_bus.publish(run_id, {
                        "type": "failed", "error": "No parsed papers available",
                    })
                    return

                # Build initial state
                initial_state: IdeaGenerationState = {
                    "project_id": project_id,
                    "run_id": run_id,
                    "paper_ids": paper_ids,
                    "parsed_papers": parsed_papers,
                    "methods": [],
                    "evidence": [],
                    "gaps": [],
                    "raw_ideas": [],
                    "critiqued_ideas": [],
                    "experiment_plans": [],
                    "iteration_count": 0,
                    "max_iterations": 2,
                    "current_step": "starting",
                    "errors": [],
                }

                # Execute the workflow with streaming to capture node progress
                await run_event_bus.publish(run_id, {
                    "type": "started", "step": "starting",
                })
                final_state = None
                async for chunk in idea_generation_workflow.astream(
                    initial_state, stream_mode="values"
                ):
                    step = chunk.get("current_step", "")
                    if step and step != (final_state or {}).get("current_step"):
                        await run_event_bus.publish(run_id, {
                            "type": "node_complete",
                            "node": step,
                            "summary": _summarize_state(step, chunk),
                        })
                    final_state = chunk

                if not final_state:
                    raise RuntimeError("Workflow produced no output")

                # Save mechanism cards
                for m in final_state.get("methods", []):
                    db.add(MechanismCardModel(
                        paper_id=m.get("paper_id", ""),
                        project_id=project_id,
                        module_name=m.get("method_name", ""),
                        stage="unknown",
                        inputs=[],
                        outputs=[],
                        description=m.get("description", ""),
                        dependencies=[],
                        replaceable=False,
                        replacement_candidates=[],
                    ))

                # Save gap cards
                for g in final_state.get("gaps", []):
                    db.add(GapCardModel(
                        project_id=project_id,
                        run_id=run_id,
                        gap_type=g.get("gap_type", "methodological"),
                        description=g.get("description", ""),
                        source_paper_ids=g.get("source_papers", []),
                        related_mechanisms=g.get("related_methods", []),
                        importance=g.get("importance", "medium"),
                        evidence_support=[],
                    ))

                # Save ideas + critic results + experiment plans
                for idea_data in final_state.get("critiqued_ideas", []):
                    if idea_data.get("verdict") in ("pass", "revise"):
                        idea = Idea(
                            project_id=project_id,
                            run_id=run_id,
                            title=idea_data.get("title", "Untitled Idea"),
                            problem_statement=idea_data.get("problem_statement"),
                            proposed_method=idea_data.get("proposed_method"),
                            novelty_analysis=idea_data.get("novelty_analysis"),
                            feasibility_score=idea_data.get("feasibility_score"),
                            evidence_refs={
                                "critique": idea_data.get("critique"),
                                "suggestions": idea_data.get("suggestions"),
                            },
                            status=IdeaStatus.draft,
                        )
                        db.add(idea)
                        await db.flush()  # get idea.id

                        # Save critic result
                        db.add(CriticResultModel(
                            idea_id=idea.id,
                            run_id=run_id,
                            dimension="comprehensive",
                            verdict=idea_data.get("verdict", "revise"),
                            score=idea_data.get("feasibility_score", 0.5),
                            reasoning=idea_data.get("critique", ""),
                            suggestions=idea_data.get("suggestions", []),
                        ))

                        # Save experiment plan if available
                        for plan in final_state.get("experiment_plans", []):
                            if plan.get("idea_id") == idea_data.get("idea_id"):
                                db.add(ExperimentPlanModel(
                                    idea_id=idea.id,
                                    run_id=run_id,
                                    baselines=plan.get("baselines", []),
                                    datasets=plan.get("datasets", []),
                                    metrics=plan.get("metrics", []),
                                    ablation_items=[],
                                    steps=plan.get("steps", []),
                                    expected_outcomes=plan.get("expected_outcomes", ""),
                                ))

                # Update run
                run.status = RunStatus.completed
                run.completed_at = datetime.now(timezone.utc)
                run.result_summary = {
                    "methods_found": len(final_state.get("methods", [])),
                    "evidence_found": len(final_state.get("evidence", [])),
                    "gaps_found": len(final_state.get("gaps", [])),
                    "ideas_generated": len(final_state.get("raw_ideas", [])),
                    "ideas_passed": sum(
                        1 for i in final_state.get("critiqued_ideas", [])
                        if i.get("verdict") in ("pass", "revise")
                    ),
                    "experiment_plans": len(final_state.get("experiment_plans", [])),
                    "errors": final_state.get("errors", []),
                }
                await db.commit()
                logger.info(f"Run {run_id} completed successfully")
                await run_event_bus.publish(run_id, {
                    "type": "completed",
                    "result_summary": run.result_summary,
                })

            except Exception as e:
                logger.error(f"Run {run_id} failed: {e}")
                run = await db.get(Run, run_id)
                if run:
                    run.status = RunStatus.failed
                    run.completed_at = datetime.now(timezone.utc)
                    run.result_summary = {"error": str(e)}
                    await db.commit()
                await run_event_bus.publish(run_id, {
                    "type": "failed", "error": str(e),
                })

    async def list_ideas(self, db: AsyncSession, project_id: str) -> list[Idea]:
        result = await db.execute(
            select(Idea)
            .where(Idea.project_id == project_id)
            .order_by(Idea.feasibility_score.desc().nullslast())
        )
        return list(result.scalars().all())

    async def get_idea(self, db: AsyncSession, idea_id: str) -> Idea | None:
        return await db.get(Idea, idea_id)

    async def get_idea_detail(self, db: AsyncSession, idea_id: str) -> dict | None:
        """Get idea with its critic results and experiment plans."""
        idea = await db.get(Idea, idea_id)
        if not idea:
            return None
        critics = await db.execute(
            select(CriticResultModel).where(CriticResultModel.idea_id == idea_id)
        )
        plans = await db.execute(
            select(ExperimentPlanModel).where(ExperimentPlanModel.idea_id == idea_id)
        )
        return {
            "idea": idea,
            "critic_results": list(critics.scalars().all()),
            "experiment_plans": list(plans.scalars().all()),
        }

    async def update_idea_status(
        self, db: AsyncSession, idea_id: str, status: IdeaStatus
    ) -> Idea | None:
        idea = await db.get(Idea, idea_id)
        if not idea:
            return None
        idea.status = status
        await db.commit()
        await db.refresh(idea)
        return idea

    async def get_run(self, db: AsyncSession, run_id: str) -> Run | None:
        return await db.get(Run, run_id)

    async def list_runs(self, db: AsyncSession, project_id: str) -> list[Run]:
        result = await db.execute(
            select(Run)
            .where(Run.project_id == project_id)
            .order_by(Run.created_at.desc())
        )
        return list(result.scalars().all())


idea_service = IdeaService()


def _summarize_state(step: str, state: dict) -> dict:
    """Create a brief summary of what changed at this workflow step."""
    return {
        "methods": len(state.get("methods", [])),
        "evidence": len(state.get("evidence", [])),
        "gaps": len(state.get("gaps", [])),
        "raw_ideas": len(state.get("raw_ideas", [])),
        "critiqued_ideas": len(state.get("critiqued_ideas", [])),
        "experiment_plans": len(state.get("experiment_plans", [])),
        "iteration": state.get("iteration_count", 0),
    }
