from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.llm_config import AgentModelBinding, LLMEndpoint, LLMProvider
from app.schemas.llm import (
    AgentBindingCreate,
    AgentBindingResponse,
    EndpointCreate,
    EndpointResponse,
    ProviderCreate,
    ProviderResponse,
)

router = APIRouter()


# --- Providers ---


@router.get("/providers", response_model=list[ProviderResponse])
async def list_providers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(LLMProvider).order_by(LLMProvider.created_at))
    return list(result.scalars().all())


@router.post("/providers", response_model=ProviderResponse, status_code=201)
async def create_provider(data: ProviderCreate, db: AsyncSession = Depends(get_db)):
    provider = LLMProvider(
        provider_id=data.provider_id,
        provider_type=data.provider_type,
        base_url=data.base_url,
        api_key_encrypted=data.api_key,  # TODO: encrypt
        api_version=data.api_version,
        extra_headers=data.extra_headers,
        enabled=data.enabled,
    )
    db.add(provider)
    await db.commit()
    await db.refresh(provider)
    return provider


@router.delete("/providers/{provider_id}", status_code=204)
async def delete_provider(provider_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(LLMProvider).where(LLMProvider.provider_id == provider_id)
    )
    provider = result.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    await db.delete(provider)
    await db.commit()


# --- Endpoints ---


@router.get("/endpoints", response_model=list[EndpointResponse])
async def list_endpoints(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(LLMEndpoint).order_by(LLMEndpoint.priority))
    return list(result.scalars().all())


@router.post("/endpoints", response_model=EndpointResponse, status_code=201)
async def create_endpoint(data: EndpointCreate, db: AsyncSession = Depends(get_db)):
    endpoint = LLMEndpoint(
        endpoint_id=data.endpoint_id,
        provider_id=data.provider_id,
        model_name=data.model_name,
        capabilities=data.capabilities,
        rpm_limit=data.rpm_limit,
        tpm_limit=data.tpm_limit,
        cost_profile=data.cost_profile,
        priority=data.priority,
        enabled=data.enabled,
    )
    db.add(endpoint)
    await db.commit()
    await db.refresh(endpoint)
    return endpoint


@router.delete("/endpoints/{endpoint_id}", status_code=204)
async def delete_endpoint(endpoint_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(LLMEndpoint).where(LLMEndpoint.endpoint_id == endpoint_id)
    )
    endpoint = result.scalar_one_or_none()
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    await db.delete(endpoint)
    await db.commit()


# --- Agent Bindings ---


@router.get("/agent-bindings", response_model=list[AgentBindingResponse])
async def list_agent_bindings(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AgentModelBinding))
    return list(result.scalars().all())


@router.post("/agent-bindings", response_model=AgentBindingResponse, status_code=201)
async def create_agent_binding(
    data: AgentBindingCreate, db: AsyncSession = Depends(get_db)
):
    binding = AgentModelBinding(
        agent_name=data.agent_name,
        primary_endpoint_id=data.primary_endpoint_id,
        secondary_endpoint_ids=data.secondary_endpoint_ids,
        temperature=data.temperature,
        max_tokens=data.max_tokens,
        timeout_sec=data.timeout_sec,
    )
    db.add(binding)
    await db.commit()
    await db.refresh(binding)
    return binding


@router.put("/agent-bindings/{agent_name}", response_model=AgentBindingResponse)
async def update_agent_binding(
    agent_name: str,
    data: AgentBindingCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AgentModelBinding).where(AgentModelBinding.agent_name == agent_name)
    )
    binding = result.scalar_one_or_none()
    if not binding:
        raise HTTPException(status_code=404, detail="Binding not found")

    binding.primary_endpoint_id = data.primary_endpoint_id
    binding.secondary_endpoint_ids = data.secondary_endpoint_ids
    binding.temperature = data.temperature
    binding.max_tokens = data.max_tokens
    binding.timeout_sec = data.timeout_sec
    await db.commit()
    await db.refresh(binding)
    return binding
