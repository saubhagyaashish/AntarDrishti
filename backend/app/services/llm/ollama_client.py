"""Ollama Cloud implementations of ExtractionClient/NarrativeClient.

Same API surface as local Ollama: `host="https://ollama.com"` +
`Authorization: Bearer $OLLAMA_API_KEY`.

Structured extraction uses the same prompt-engineering pattern as the
Anthropic client (explicit JSON schema in the prompt, parse the text
response) rather than Ollama's native `format=<json schema>` parameter.
This was empirically verified, not assumed: live-tested against real
Ollama Cloud, `format=` does not reliably hold when an `images` field is
also present on the message — `gemma4:31b` returned the bare scalar
`42` instead of `{"number": 42}`, and `qwen3.5:397b` ignored the format
constraint entirely and answered in prose. The prompt-engineered
approach produced correctly-shaped JSON from both models in the same
test. Worth re-checking if Ollama's vision+structured-output handling
improves later.
"""

import json
import time
from collections.abc import AsyncIterator
from typing import TypeVar

from ollama import AsyncClient
from pydantic import BaseModel

from app.core.config import Settings
from app.core.logging import get_logger
from app.services.llm.pricing import estimate_cost

SchemaT = TypeVar("SchemaT", bound=BaseModel)
_log = get_logger(__name__)


def _client(settings: Settings) -> AsyncClient:
    return AsyncClient(
        host=settings.llm.ollama_base_url, headers={"Authorization": f"Bearer {settings.llm.ollama_api_key}"}
    )


class OllamaExtractionClient:
    def __init__(self, settings: Settings):
        self._client = _client(settings)
        self._model = settings.llm.ollama_extraction_model
        self._temperature = settings.llm.factual_temperature

    async def extract(self, image_bytes: bytes, prompt: str, schema: type[SchemaT]) -> SchemaT:
        schema_json = json.dumps(schema.model_json_schema())
        full_prompt = (
            f"{prompt}\n\nRespond with ONLY valid JSON matching this schema, no prose, "
            f"no markdown fences. Use null for any field you cannot read confidently.\n{schema_json}"
        )
        start = time.perf_counter()
        response = await self._client.chat(
            model=self._model,
            messages=[{"role": "user", "content": full_prompt, "images": [image_bytes]}],
            options={"temperature": self._temperature},
        )
        duration_ms = (time.perf_counter() - start) * 1000

        input_tokens = response.prompt_eval_count or 0
        output_tokens = response.eval_count or 0
        _log.info(
            "llm_extraction_call",
            provider="ollama",
            model=self._model,
            duration_ms=round(duration_ms, 2),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            estimated_cost_usd=estimate_cost("ollama", self._model, input_tokens, output_tokens),
        )

        content = response.message.content.strip()
        if content.startswith("```"):
            first_newline = content.find("\n")
            if first_newline != -1:
                content = content[first_newline:].strip()
            else:
                content = content[3:].strip()
            if content.endswith("```"):
                content = content[:-3].strip()

        return schema.model_validate_json(content)


class OllamaNarrativeClient:
    def __init__(self, settings: Settings, *, model: str | None = None):
        self._client = _client(settings)
        # See AnthropicNarrativeClient's matching `model` override —
        # same reasoning: Phase 7's teaser generation reuses this class
        # with a different model, default behavior is unchanged.
        self._model = model or settings.llm.ollama_narrative_model

    async def generate_stream(self, prompt: str, temperature: float, chart_context: str) -> AsyncIterator[str]:
        # No prompt-caching mechanism on Ollama Cloud (unlike Anthropic's
        # cache_control) — chart_context is just prepended to every call.
        # Documented no-op, not a silent gap: see protocols.py.
        messages = [
            {"role": "system", "content": chart_context},
            {"role": "user", "content": prompt},
        ]
        start = time.perf_counter()
        stream = await self._client.chat(
            model=self._model, messages=messages, stream=True, options={"temperature": temperature}
        )
        input_tokens = 0
        output_tokens = 0
        async for chunk in stream:
            if chunk.message.content:
                yield chunk.message.content
            # Token counts are only populated on the final chunk (done=True).
            if chunk.done:
                input_tokens = chunk.prompt_eval_count or 0
                output_tokens = chunk.eval_count or 0

        duration_ms = (time.perf_counter() - start) * 1000
        _log.info(
            "llm_narrative_call",
            provider="ollama",
            model=self._model,
            duration_ms=round(duration_ms, 2),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            estimated_cost_usd=estimate_cost("ollama", self._model, input_tokens, output_tokens),
        )
