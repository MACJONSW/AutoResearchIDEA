import json
import logging
from typing import Any, Type

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm_gateway.binding import BindingManager
from app.llm_gateway.models import AgentBinding, LLMResponse
from app.llm_gateway.router import LLMRouter

logger = logging.getLogger(__name__)


class LLMClient:
    """Unified LLM client that routes calls through the gateway based on agent bindings."""

    def __init__(self):
        self._router = LLMRouter()
        self._binding_manager = BindingManager()
        self._bindings: dict[str, AgentBinding] = {}
        self._initialized = False

    async def initialize(self, db: AsyncSession):
        providers = await self._binding_manager.load_providers(db)
        endpoints = await self._binding_manager.load_endpoints(db)
        self._bindings = await self._binding_manager.load_bindings(db)
        self._router.configure(providers, endpoints)
        self._initialized = True
        logger.info(
            f"LLM Client initialized: {len(providers)} providers, "
            f"{len(endpoints)} endpoints, {len(self._bindings)} bindings"
        )

    async def generate(
        self,
        agent_name: str,
        messages: list[dict],
        db: AsyncSession | None = None,
        **kwargs,
    ) -> LLMResponse:
        if not self._initialized and db:
            await self.initialize(db)

        binding = self._bindings.get(agent_name)
        if not binding:
            raise ValueError(f"No model binding found for agent: {agent_name}")

        endpoint_chain = self._binding_manager.resolve_endpoint_chain(binding)

        response = await self._router.completion_with_fallback(
            endpoint_ids=endpoint_chain,
            messages=messages,
            temperature=kwargs.pop("temperature", binding.temperature),
            max_tokens=kwargs.pop("max_tokens", binding.max_tokens),
            **kwargs,
        )
        logger.info("Agent '%s' used model: %s (%s)", agent_name, response.model, response.provider)
        return response

    async def generate_structured(
        self,
        agent_name: str,
        messages: list[dict],
        output_schema: Type[BaseModel],
        db: AsyncSession | None = None,
        **kwargs,
    ) -> tuple[BaseModel, LLMResponse]:
        schema_json = output_schema.model_json_schema()
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": output_schema.__name__,
                "schema": schema_json,
            },
        }

        response = await self.generate(
            agent_name=agent_name,
            messages=messages,
            db=db,
            response_format=response_format,
            **kwargs,
        )

        parsed = output_schema.model_validate_json(response.content)
        return parsed, response

    async def analyze_image(
        self,
        agent_name: str,
        image_url: str,
        prompt: str,
        db: AsyncSession | None = None,
        **kwargs,
    ) -> LLMResponse:
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": image_url}},
                ],
            }
        ]
        return await self.generate(agent_name=agent_name, messages=messages, db=db, **kwargs)


# Singleton instance
llm_client = LLMClient()
