"""Proof-of-concept for the provider-swappable LLM abstraction itself
(Phase 4 plan, section 4.2) — before building Reading Generation on top
of it, prove both an extraction call (vision + structured JSON) and a
narrative call (streamed text) actually work through each configured
provider.

Ollama runs live if `LLM_OLLAMA_API_KEY` is set (real key, real Ollama
Cloud API). Anthropic runs live only if `LLM_ANTHROPIC_API_KEY` is also
set; otherwise the SDK boundary is mocked so this still exercises our
own prompt-construction/response-parsing code, just not the network.
"""

import io
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import Image, ImageDraw
from pydantic import BaseModel

from app.core.config import get_settings
from app.services.llm.anthropic_client import AnthropicExtractionClient, AnthropicNarrativeClient
from app.services.llm.ollama_client import OllamaExtractionClient, OllamaNarrativeClient

settings = get_settings()


class NumberExtraction(BaseModel):
    number: int | None


def _synthetic_number_image(number: int) -> bytes:
    image = Image.new("RGB", (200, 100), color="white")
    draw = ImageDraw.Draw(image)
    draw.text((50, 30), str(number), fill="black")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


@pytest.mark.skipif(not settings.llm.ollama_api_key, reason="LLM_OLLAMA_API_KEY not configured")
async def test_ollama_extraction_reads_number_from_image():
    client = OllamaExtractionClient(settings)
    image_bytes = _synthetic_number_image(42)
    result = await client.extract(
        image_bytes, "What number is written in this image? Extract it.", NumberExtraction
    )
    assert result.number == 42


@pytest.mark.skipif(not settings.llm.ollama_api_key, reason="LLM_OLLAMA_API_KEY not configured")
async def test_ollama_narrative_streams_text():
    client = OllamaNarrativeClient(settings)
    chunks = [
        chunk
        async for chunk in client.generate_stream(
            prompt="Reply with exactly one word: hello", temperature=0.0, chart_context="(no context needed)"
        )
    ]
    full_text = "".join(chunks)
    assert len(chunks) >= 1
    assert "hello" in full_text.lower()


async def test_anthropic_extraction_parses_structured_response(monkeypatch: pytest.MonkeyPatch):
    if settings.llm.anthropic_api_key:
        client = AnthropicExtractionClient(settings)
        image_bytes = _synthetic_number_image(42)
        result = await client.extract(image_bytes, "What number is written?", NumberExtraction)
        assert result.number == 42
        return

    client = AnthropicExtractionClient(settings)
    fake_block = MagicMock(type="text", text='{"number": 42}')
    fake_message = MagicMock(content=[fake_block])
    monkeypatch.setattr(client._client.messages, "create", AsyncMock(return_value=fake_message))

    result = await client.extract(_synthetic_number_image(42), "What number?", NumberExtraction)
    assert result.number == 42


async def test_anthropic_narrative_streams_text(monkeypatch: pytest.MonkeyPatch):
    if settings.llm.anthropic_api_key:
        client = AnthropicNarrativeClient(settings)
        chunks = [
            chunk
            async for chunk in client.generate_stream(
                prompt="Reply with exactly one word: hello", temperature=0.0, chart_context="(no context needed)"
            )
        ]
        assert "hello" in "".join(chunks).lower()
        return

    client = AnthropicNarrativeClient(settings)

    class _FakeStreamManager:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        @property
        def text_stream(self) -> AsyncIterator[str]:
            async def _gen() -> AsyncIterator[str]:
                for word in ["hello", " world"]:
                    yield word

            return _gen()

        async def get_final_message(self):
            fake_usage = MagicMock(input_tokens=10, output_tokens=2, cache_read_input_tokens=0)
            return MagicMock(usage=fake_usage)

    def _fake_stream(**kwargs):
        return _FakeStreamManager()

    monkeypatch.setattr(client._client.messages, "stream", _fake_stream)

    chunks = [
        chunk
        async for chunk in client.generate_stream(prompt="say hello", temperature=0.0, chart_context="ctx")
    ]
    assert "".join(chunks) == "hello world"
