from abc import ABC, abstractmethod
from typing import Any

from app.llm_gateway.models import LLMResponse


class BaseAdapter(ABC):
    """Base class for provider-native adapters.

    Use these for advanced provider-specific features that can't be
    abstracted through the unified LiteLLM interface.
    """

    @abstractmethod
    async def call(self, messages: list[dict], **kwargs) -> LLMResponse:
        ...

    @abstractmethod
    async def analyze_document(self, file_path: str, prompt: str, **kwargs) -> LLMResponse:
        ...
