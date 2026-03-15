import base64
import time
from pathlib import Path

from openai import AsyncOpenAI

from app.llm_gateway.adapters.base import BaseAdapter
from app.llm_gateway.models import LLMResponse


class OpenAIAdapter(BaseAdapter):
    """Native OpenAI adapter for Responses API, Vision, and tool calling."""

    def __init__(self, api_key: str, base_url: str | None = None):
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def call(self, messages: list[dict], **kwargs) -> LLMResponse:
        model = kwargs.pop("model", "gpt-4o")
        start = time.time()

        response = await self._client.chat.completions.create(
            model=model, messages=messages, **kwargs
        )
        latency_ms = int((time.time() - start) * 1000)

        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=response.model,
            provider="openai",
            prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
            completion_tokens=response.usage.completion_tokens if response.usage else 0,
            latency_ms=latency_ms,
        )

    async def analyze_document(self, file_path: str, prompt: str, **kwargs) -> LLMResponse:
        path = Path(file_path)
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode()

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:application/pdf;base64,{data}"},
                    },
                ],
            }
        ]
        return await self.call(messages, **kwargs)
