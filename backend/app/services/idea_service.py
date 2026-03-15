import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.workflows import get_workflow
from app.agents.state import IdeaGenerationState
from app.llm_gateway.client import llm_client
from app.models.cards import (
    CriticResultModel,
    ExperimentPlanModel,
    GapCardModel,
    MechanismCardModel,
    NoveltyResultModel,
)
from app.models.idea import Idea, IdeaStatus
from app.models.paper import Paper
from app.models.run import Run, RunStatus
from app.services.memory_service import memory_service
from app.services.run_events import run_event_bus
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)


class IdeaService:
    async def start_run(
        self, db: AsyncSession, project_id: str, paper_ids: list[str], config: dict | None = None
    ) -> Run:
        workflow_type = (config or {}).pop("workflow_type", None) or "fast_scan"
        run = Run(
            project_id=project_id,
            paper_ids=paper_ids,
            workflow_type=workflow_type,
            status=RunStatus.pending,
            config=config,
        )
        db.add(run)
        await db.commit()
        await db.refresh(run)

        # Start the workflow in the background
        asyncio.create_task(
            self._execute_run(run.id, project_id, paper_ids, workflow_type, config)
        )
        return run

    async def _execute_run(
        self, run_id: str, project_id: str, paper_ids: list[str],
        workflow_type: str = "fast_scan", config: dict | None = None,
    ):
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
                    "landscape_map": {
                        "sub_directions": [],
                        "gaps_identified": [],
                        "open_problems": [],
                        "key_terms": [],
                        "arxiv_papers": [],
                    },
                    "methods": [],
                    "evidence": [],
                    "limitations": [],
                    "evaluations": [],
                    "gaps": [],
                    "raw_ideas": [],
                    "conservative_ideas": [],
                    "novel_ideas": [],
                    "critiqued_ideas": [],
                    "judge_verdicts": [],
                    "revised_ideas": [],
                    "retrieved_memories": [],
                    "novelty_results": [],
                    "experiment_plans": [],
                    "iteration_count": 0,
                    "max_iterations": 2,
                    "current_step": "starting",
                    "errors": [],
                }

                # For idea_review workflow, inject input_ideas into raw_ideas
                if workflow_type == "idea_review" and config:
                    input_ideas = config.get("input_ideas", [])
                    if input_ideas:
                        import uuid
                        from app.agents.state import RawIdea
                        initial_state["raw_ideas"] = [
                            RawIdea(
                                idea_id=str(uuid.uuid4())[:8],
                                title=idea.get("title", "Untitled"),
                                problem_statement=idea.get("problem_statement", ""),
                                proposed_method=idea.get("proposed_method", ""),
                                novelty_analysis=idea.get("novelty_analysis", ""),
                                related_gaps=[],
                                inspiration_sources=[],
                                contribution_type=idea.get("contribution_type", "empirical"),
                                risk_level=idea.get("risk_level", "medium"),
                                estimated_effort=idea.get("estimated_effort", "weeks"),
                            )
                            for idea in input_ideas
                        ]

                # Select compiled workflow from registry
                workflow = get_workflow(workflow_type)

                # Execute the workflow with streaming to capture node progress
                await run_event_bus.publish(run_id, {
                    "type": "started", "step": "starting",
                })
                final_state = None
                async for chunk in workflow.astream(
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
                # Build idea_id → db idea mapping for novelty result matching
                idea_id_map: dict[str, Idea] = {}  # workflow idea_id → DB Idea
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
                            risk_level=idea_data.get("risk_level"),
                            contribution_type=idea_data.get("contribution_type"),
                            reviewer_objection=idea_data.get("reviewer_objection"),
                        )
                        db.add(idea)
                        await db.flush()  # get idea.id

                        # Generate embedding for the idea (best-effort)
                        try:
                            await embedding_service.embed_idea(
                                db, idea.id, idea.title,
                                idea.problem_statement or "",
                                idea.proposed_method or "",
                            )
                        except Exception:
                            logger.debug("Idea embedding skipped for %s", idea.id)

                        # Track mapping for novelty results
                        workflow_idea_id = idea_data.get("idea_id", "")
                        if workflow_idea_id:
                            idea_id_map[workflow_idea_id] = idea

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

                # Save novelty results and update idea novelty_score
                for nr in final_state.get("novelty_results", []):
                    workflow_idea_id = nr.get("idea_id", "")
                    db_idea = idea_id_map.get(workflow_idea_id)
                    if db_idea:
                        db.add(NoveltyResultModel(
                            idea_id=db_idea.id,
                            run_id=run_id,
                            novelty_score=nr.get("novelty_score", 5.0),
                            closest_work=nr.get("closest_work", ""),
                            differentiation=nr.get("differentiation", ""),
                            recommendation=nr.get("recommendation", "proceed_with_caution"),
                            positioning=nr.get("positioning", ""),
                        ))
                        db_idea.novelty_score = nr.get("novelty_score", 5.0)

                # Save judge ranks
                for jv in final_state.get("judge_verdicts", []):
                    db_idea = idea_id_map.get(jv.get("idea_id", ""))
                    if db_idea:
                        db_idea.judge_rank = jv.get("rank")

                # Generate embeddings for saved ideas (best-effort)
                try:
                    for _wf_id, db_idea in idea_id_map.items():
                        await embedding_service.embed_idea(
                            db, db_idea.id, db_idea.title,
                            db_idea.problem_statement or "",
                            db_idea.proposed_method or "",
                        )
                except Exception as emb_err:
                    logger.warning("Embedding generation failed (non-fatal): %s", emb_err)

                # Write memories from this run for future use
                await memory_service.write_run_memories(
                    db, project_id, run_id, final_state
                )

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
                    "novelty_checked": len(final_state.get("novelty_results", [])),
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
        """Get idea with its critic results, experiment plans, and novelty results."""
        idea = await db.get(Idea, idea_id)
        if not idea:
            return None
        critics = await db.execute(
            select(CriticResultModel).where(CriticResultModel.idea_id == idea_id)
        )
        plans = await db.execute(
            select(ExperimentPlanModel).where(ExperimentPlanModel.idea_id == idea_id)
        )
        novelty = await db.execute(
            select(NoveltyResultModel).where(NoveltyResultModel.idea_id == idea_id)
        )
        return {
            "idea": idea,
            "critic_results": list(critics.scalars().all()),
            "experiment_plans": list(plans.scalars().all()),
            "novelty_results": list(novelty.scalars().all()),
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
        "novelty_results": len(state.get("novelty_results", [])),
        "experiment_plans": len(state.get("experiment_plans", [])),
        "iteration": state.get("iteration_count", 0),
    }
