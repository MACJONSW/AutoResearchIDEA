import json
import logging
import time
from typing import Any

import litellm
from litellm import Router

from app.llm_gateway.models import (
    AgentBinding,
    EndpointConfig,
    LLMResponse,
    ProviderConfig,
)

logger = logging.getLogger(__name__)

# Suppress litellm verbose output
litellm.suppress_debug_info = True


class LLMRouter:
    """Wraps LiteLLM Router for multi-provider routing with fallback."""

    def __init__(self):
        self._providers: dict[str, ProviderConfig] = {}
        self._endpoints: dict[str, EndpointConfig] = {}
        self._router: Router | None = None

    def configure(
        self,
        providers: list[ProviderConfig],
        endpoints: list[EndpointConfig],
    ):
        self._providers = {p.provider_id: p for p in providers}
        self._endpoints = {e.endpoint_id: e for e in endpoints}
        self._build_router()

    def _build_router(self):
        model_list = []
        for ep in self._endpoints.values():
            if not ep.enabled:
                continue
            provider = self._providers.get(ep.provider_id)
            if not provider or not provider.enabled:
                continue

            litellm_params = {
                "model": self._litellm_model_name(provider, ep),
                "api_key": provider.api_key,
            }
            if provider.base_url:
                litellm_params["api_base"] = provider.base_url
            if provider.api_version:
                litellm_params["api_version"] = provider.api_version

            model_list.append({
                "model_name": ep.endpoint_id,
                "litellm_params": litellm_params,
                "model_info": {
                    "id": ep.endpoint_id,
                },
            })

        if model_list:
            self._router = Router(
                model_list=model_list,
                routing_strategy="simple-shuffle",
                num_retries=2,
                timeout=120,
            )
        else:
            self._router = None

    def _litellm_model_name(self, provider: ProviderConfig, endpoint: EndpointConfig) -> str:
        prefix_map = {
            "openai": "",
            "anthropic": "anthropic/",
            "gemini": "gemini/",
            "openai_compatible": "openai/",
        }
        prefix = prefix_map.get(provider.provider_type.value, "")
        return f"{prefix}{endpoint.model_name}"

    async def completion(
        self,
        endpoint_id: str,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: dict | None = None,
        **kwargs,
    ) -> LLMResponse:
        if not self._router:
            raise RuntimeError("LLM Router not configured. Add providers and endpoints first.")

        start = time.time()
        call_kwargs: dict[str, Any] = {
            "model": endpoint_id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs,
        }
        if response_format:
            call_kwargs["response_format"] = response_format

        response = await self._router.acompletion(**call_kwargs)
        latency_ms = int((time.time() - start) * 1000)

        usage = response.usage
        endpoint = self._endpoints.get(endpoint_id)
        cost = 0.0
        if endpoint and usage:
            input_cost = (endpoint.cost_per_input_token or 0) * (usage.prompt_tokens or 0)
            output_cost = (endpoint.cost_per_output_token or 0) * (usage.completion_tokens or 0)
            cost = input_cost + output_cost

        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=response.model or endpoint_id,
            provider=endpoint.provider_id if endpoint else "unknown",
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            latency_ms=latency_ms,
            cost=cost,
        )

    async def completion_with_fallback(
        self,
        endpoint_ids: list[str],
        messages: list[dict],
        **kwargs,
    ) -> LLMResponse:
        last_error = None
        for eid in endpoint_ids:
            try:
                return await self.completion(endpoint_id=eid, messages=messages, **kwargs)
            except Exception as e:
                logger.warning(f"Endpoint {eid} failed: {e}, trying next...")
                last_error = e
        raise RuntimeError(f"All endpoints failed. Last error: {last_error}")
