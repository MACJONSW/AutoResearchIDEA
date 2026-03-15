import time

import anthropic

from app.llm_gateway.adapters.base import BaseAdapter
from app.llm_gateway.models import LLMResponse


class AnthropicAdapter(BaseAdapter):
    """Native Anthropic adapter for Claude long-context and extended thinking."""

    def __init__(self, api_key: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def call(self, messages: list[dict], **kwargs) -> LLMResponse:
        model = kwargs.pop("model", "claude-sonnet-4-20250514")
        max_tokens = kwargs.pop("max_tokens", 4096)
        system = kwargs.pop("system", None)
        start = time.time()

        call_kwargs = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            **kwargs,
        }
        if system:
            call_kwargs["system"] = system

        response = await self._client.messages.create(**call_kwargs)
        latency_ms = int((time.time() - start) * 1000)

        content = ""
        for block in response.content:
            if block.type == "text":
                content += block.text

        return LLMResponse(
            content=content,
            model=response.model,
            provider="anthropic",
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
            latency_ms=latency_ms,
        )

    async def analyze_document(self, file_path: str, prompt: str, **kwargs) -> LLMResponse:
        import base64
        from pathlib import Path

        path = Path(file_path)
        with open(path, "rb") as f:
            data = base64.standard_b64encode(f.read()).decode()

        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": data,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        return await self.call(messages, **kwargs)
