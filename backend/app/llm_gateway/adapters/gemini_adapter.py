import time
from pathlib import Path

from google import genai
from google.genai import types

from app.llm_gateway.adapters.base import BaseAdapter
from app.llm_gateway.models import LLMResponse


class GeminiAdapter(BaseAdapter):
    """Native Gemini adapter for document understanding and Files API."""

    def __init__(self, api_key: str):
        self._client = genai.Client(api_key=api_key)

    async def call(self, messages: list[dict], **kwargs) -> LLMResponse:
        model = kwargs.pop("model", "gemini-2.5-pro")
        start = time.time()

        contents = []
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, str):
                contents.append(types.Content(
                    role="user" if msg["role"] == "user" else "model",
                    parts=[types.Part.from_text(text=content)],
                ))

        response = await self._client.aio.models.generate_content(
            model=model, contents=contents, **kwargs
        )
        latency_ms = int((time.time() - start) * 1000)

        return LLMResponse(
            content=response.text or "",
            model=model,
            provider="gemini",
            prompt_tokens=getattr(response.usage_metadata, "prompt_token_count", 0) if response.usage_metadata else 0,
            completion_tokens=getattr(response.usage_metadata, "candidates_token_count", 0) if response.usage_metadata else 0,
            latency_ms=latency_ms,
        )

    async def analyze_document(self, file_path: str, prompt: str, **kwargs) -> LLMResponse:
        model = kwargs.pop("model", "gemini-2.5-pro")
        start = time.time()

        path = Path(file_path)
        uploaded_file = await self._client.aio.files.upload(file=path)

        response = await self._client.aio.models.generate_content(
            model=model,
            contents=[uploaded_file, prompt],
        )
        latency_ms = int((time.time() - start) * 1000)

        return LLMResponse(
            content=response.text or "",
            model=model,
            provider="gemini",
            prompt_tokens=getattr(response.usage_metadata, "prompt_token_count", 0) if response.usage_metadata else 0,
            completion_tokens=getattr(response.usage_metadata, "candidates_token_count", 0) if response.usage_metadata else 0,
            latency_ms=latency_ms,
        )
