"""Anthropic implementations of ExtractionClient/NarrativeClient.

Structured extraction uses the prompt-engineering pattern (explicit
JSON schema in the prompt, parse the text response) rather than the
SDK's newer `output_format` parameter — that parameter's exact response
shape hasn't been verified against a live key in this environment, and
prompt-based JSON extraction is the long-established, certain-to-work
approach (see Phase 0 research: explicit schema + "return strict JSON,
no prose" reliably avoids hallucinated fields). Revisit once a real
`ANTHROPIC_API_KEY` is available to verify the newer API directly.
"""

import base64
import json
import time
from collections.abc import AsyncIterator
from typing import TypeVar

from anthropic import AsyncAnthropic
from pydantic import BaseModel

from app.core.config import Settings
from app.core.logging import get_logger
from app.services.llm.pricing import estimate_cost

SchemaT = TypeVar("SchemaT", bound=BaseModel)

_EXTRACTION_MAX_TOKENS = 2048
_NARRATIVE_MAX_TOKENS = 4096
_log = get_logger(__name__)


class AnthropicExtractionClient:
    def __init__(self, settings: Settings):
        self._client = AsyncAnthropic(api_key=settings.llm.anthropic_api_key)
        self._model = settings.llm.anthropic_extraction_model
        self._temperature = settings.llm.factual_temperature

    async def extract(self, image_bytes: bytes, prompt: str, schema: type[SchemaT]) -> SchemaT:
        image_b64 = base64.standard_b64encode(image_bytes).decode()
        schema_json = json.dumps(schema.model_json_schema())
        full_prompt = (
            f"{prompt}\n\nRespond with ONLY valid JSON matching this schema, no prose, "
            f"no markdown fences. Use null for any field you cannot read confidently.\n{schema_json}"
        )
        start = time.perf_counter()
        message = await self._client.messages.create(
            model=self._model,
            max_tokens=_EXTRACTION_MAX_TOKENS,
            temperature=self._temperature,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": image_b64}},
                        {"type": "text", "text": full_prompt},
                    ],
                }
            ],
        )
        duration_ms = (time.perf_counter() - start) * 1000

        _log.info(
            "llm_extraction_call",
            provider="anthropic",
            model=self._model,
            duration_ms=round(duration_ms, 2),
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
            estimated_cost_usd=estimate_cost(
                "anthropic", self._model, message.usage.input_tokens, message.usage.output_tokens
            ),
        )

        text = "".join(block.text for block in message.content if block.type == "text").strip()
        if text.startswith("```"):
            first_newline = text.find("\n")
            if first_newline != -1:
                text = text[first_newline:].strip()
            else:
                text = text[3:].strip()
            if text.endswith("```"):
                text = text[:-3].strip()

        return schema.model_validate_json(text)


class AnthropicNarrativeClient:
    def __init__(self, settings: Settings, *, model: str | None = None):
        self._client = AsyncAnthropic(api_key=settings.llm.anthropic_api_key)
        # `model` override lets the same client class serve a second
        # role (Phase 7's teaser generation) with a different, cheaper
        # model than the paid narrative pipeline — default behavior for
        # every existing call site is unchanged.
        self._model = model or settings.llm.anthropic_narrative_model

    async def generate_stream(self, prompt: str, temperature: float, chart_context: str) -> AsyncIterator[str]:
        # Prompt-caching (PROJECT.md §9's main cost saver): the chart
        # JSON is identical across every reading/chat turn for a
        # profile, so cache it — only the per-turn prompt is fresh.
        system = [{"type": "text", "text": chart_context, "cache_control": {"type": "ephemeral"}}]

        start = time.perf_counter()
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=_NARRATIVE_MAX_TOKENS,
            temperature=temperature,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            async for text in stream.text_stream:
                yield text

            final_message = await stream.get_final_message()
            duration_ms = (time.perf_counter() - start) * 1000
            _log.info(
                "llm_narrative_call",
                provider="anthropic",
                model=self._model,
                duration_ms=round(duration_ms, 2),
                input_tokens=final_message.usage.input_tokens,
                output_tokens=final_message.usage.output_tokens,
                cache_read_input_tokens=final_message.usage.cache_read_input_tokens,
                estimated_cost_usd=estimate_cost(
                    "anthropic", self._model, final_message.usage.input_tokens, final_message.usage.output_tokens
                ),
            )
