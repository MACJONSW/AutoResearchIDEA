"""Seed script: register qwen3.5-flash endpoint + configure dual-model adversarial bindings.

Usage:
    cd backend && python -m scripts.seed_dual_model

Idempotent — safe to run multiple times.
"""

import asyncio
import logging
import sys
from pathlib import Path

# Ensure backend root is on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.database import async_session
from app.models.llm_config import AgentModelBinding, LLMEndpoint

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

PLUS_ENDPOINT_ID = "dashscope-qwen35-plus"
FLASH_ENDPOINT_ID = "dashscope-qwen35-flash"
PROVIDER_ID = "dashscope"

# Dual-model adversarial binding configuration
# Model A (qwen3.5-plus): creative / analytical tasks
# Model B (qwen3.5-flash): independent critique / verification
BINDINGS = {
    # Model A (qwen3.5-plus): creative / analytical tasks
    "landscape_surveyor":      {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.4, "max_tokens": 8192},
    "method_reader":           {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.3, "max_tokens": 4096},
    "evidence_reader":         {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.3, "max_tokens": 4096},
    "limitation_reader":       {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.3, "max_tokens": 4096},
    "evaluation_reader":       {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.3, "max_tokens": 4096},
    "gap_synthesizer":         {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.5, "max_tokens": 4096},
    "idea_generator":          {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.8, "max_tokens": 8192},
    "conservative_generator":  {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.4, "max_tokens": 8192},
    "novel_generator":         {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.9, "max_tokens": 8192},
    "experiment_planner":      {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.5, "max_tokens": 4096},
    "revision_agent":          {"primary": PLUS_ENDPOINT_ID, "secondary": [FLASH_ENDPOINT_ID], "temperature": 0.5, "max_tokens": 8192},
    # Model B (qwen3.5-flash): independent critique / verification
    "critic":                  {"primary": FLASH_ENDPOINT_ID, "secondary": [PLUS_ENDPOINT_ID], "temperature": 0.3, "max_tokens": 4096},
    "novelty_checker":         {"primary": FLASH_ENDPOINT_ID, "secondary": [PLUS_ENDPOINT_ID], "temperature": 0.3, "max_tokens": 4096},
    "novelty_critic":          {"primary": FLASH_ENDPOINT_ID, "secondary": [PLUS_ENDPOINT_ID], "temperature": 0.3, "max_tokens": 4096},
    "feasibility_critic":      {"primary": FLASH_ENDPOINT_ID, "secondary": [PLUS_ENDPOINT_ID], "temperature": 0.3, "max_tokens": 4096},
    "judge":                   {"primary": FLASH_ENDPOINT_ID, "secondary": [PLUS_ENDPOINT_ID], "temperature": 0.2, "max_tokens": 4096},
}


async def seed():
    async with async_session() as db:
        # Step 1: Ensure qwen3.5-flash endpoint exists
        result = await db.execute(
            select(LLMEndpoint).where(LLMEndpoint.endpoint_id == FLASH_ENDPOINT_ID)
        )
        flash_ep = result.scalar_one_or_none()

        if flash_ep:
            logger.info("✓ Endpoint '%s' already exists", FLASH_ENDPOINT_ID)
        else:
            flash_ep = LLMEndpoint(
                endpoint_id=FLASH_ENDPOINT_ID,
                provider_id=PROVIDER_ID,
                model_name="qwen3.5-flash",
                capabilities=["text", "structured_output"],
                cost_profile={"input": 0.0, "output": 0.0},
                priority=2,
                enabled=True,
            )
            db.add(flash_ep)
            await db.flush()
            logger.info("+ Created endpoint '%s' (model=qwen3.5-flash)", FLASH_ENDPOINT_ID)

        # Step 2: Create or update all agent bindings
        for agent_name, config in BINDINGS.items():
            result = await db.execute(
                select(AgentModelBinding).where(AgentModelBinding.agent_name == agent_name)
            )
            binding = result.scalar_one_or_none()

            if binding:
                binding.primary_endpoint_id = config["primary"]
                binding.secondary_endpoint_ids = config["secondary"]
                binding.temperature = config["temperature"]
                binding.max_tokens = config["max_tokens"]
                logger.info("~ Updated binding '%s' → %s", agent_name, config["primary"])
            else:
                binding = AgentModelBinding(
                    agent_name=agent_name,
                    primary_endpoint_id=config["primary"],
                    secondary_endpoint_ids=config["secondary"],
                    temperature=config["temperature"],
                    max_tokens=config["max_tokens"],
                    timeout_sec=120,
                )
                db.add(binding)
                logger.info("+ Created binding '%s' → %s", agent_name, config["primary"])

        await db.commit()

    logger.info("\nDual-model adversarial setup complete:")
    logger.info("  Model A (qwen3.5-plus):  landscape_surveyor, method_reader, evidence_reader, limitation_reader, evaluation_reader, gap_synthesizer, idea_generator, conservative_generator, novel_generator, experiment_planner, revision_agent")
    logger.info("  Model B (qwen3.5-flash): critic, novelty_checker, novelty_critic, feasibility_critic, judge")


if __name__ == "__main__":
    asyncio.run(seed())
