import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.llm_config import AgentModelBinding, LLMEndpoint, LLMProvider
from app.llm_gateway.models import (
    AgentBinding,
    EndpointConfig,
    ModelCapability,
    ProviderConfig,
    ProviderType,
)

logger = logging.getLogger(__name__)


class BindingManager:
    """Loads agent-model bindings from DB and resolves endpoint chains."""

    async def load_providers(self, db: AsyncSession) -> list[ProviderConfig]:
        result = await db.execute(select(LLMProvider).where(LLMProvider.enabled.is_(True)))
        providers = result.scalars().all()
        configs = []
        for p in providers:
            configs.append(ProviderConfig(
                provider_id=p.provider_id,
                provider_type=ProviderType(p.provider_type),
                api_key=p.api_key_encrypted or "",  # TODO: decrypt
                base_url=p.base_url,
                api_version=p.api_version,
                extra_headers=p.extra_headers,
            ))
        return configs

    async def load_endpoints(self, db: AsyncSession) -> list[EndpointConfig]:
        result = await db.execute(select(LLMEndpoint).where(LLMEndpoint.enabled.is_(True)))
        endpoints = result.scalars().all()
        configs = []
        valid_caps = {m.value for m in ModelCapability}
        for e in endpoints:
            caps = []
            if e.capabilities:
                caps = [ModelCapability(c) for c in e.capabilities if c in valid_caps]
            cost_profile = e.cost_profile or {}
            configs.append(EndpointConfig(
                endpoint_id=e.endpoint_id,
                provider_id=e.provider_id,
                model_name=e.model_name,
                capabilities=caps,
                rpm_limit=e.rpm_limit,
                tpm_limit=e.tpm_limit,
                cost_per_input_token=cost_profile.get("input"),
                cost_per_output_token=cost_profile.get("output"),
                priority=e.priority,
            ))
        return configs

    async def load_bindings(self, db: AsyncSession) -> dict[str, AgentBinding]:
        result = await db.execute(select(AgentModelBinding))
        bindings = result.scalars().all()
        return {
            b.agent_name: AgentBinding(
                agent_name=b.agent_name,
                primary_endpoint_id=b.primary_endpoint_id,
                secondary_endpoint_ids=b.secondary_endpoint_ids or [],
                temperature=b.temperature or 0.7,
                max_tokens=b.max_tokens or 4096,
                timeout_sec=b.timeout_sec or 120,
            )
            for b in bindings
        }

    def resolve_endpoint_chain(self, binding: AgentBinding) -> list[str]:
        chain = [binding.primary_endpoint_id]
        chain.extend(binding.secondary_endpoint_ids)
        return chain
