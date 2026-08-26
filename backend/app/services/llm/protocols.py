"""Every LLM call site in this codebase depends on these two Protocols,
never a concrete client class — that's what makes the Anthropic/Ollama
provider switch invisible to callers (Reading Generation now, OCR/
Ingestion and Palm Analysis in Phase 5).
"""

from collections.abc import AsyncIterator
from typing import Protocol, TypeVar

from pydantic import BaseModel

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class ExtractionClient(Protocol):
    """Vision + structured-JSON extraction (OCR, palm feature reading)."""

    async def extract(self, image_bytes: bytes, prompt: str, schema: type[SchemaT]) -> SchemaT: ...


class NarrativeClient(Protocol):
    """Long-form text generation, streamed — PROJECT.md's NFR that
    reading generation streams to the client rather than blocking on
    full completion.

    `chart_context` is the grounding chart JSON, identical across every
    reading/chat turn for a profile. Anthropic implementations cache it
    (PROJECT.md §9's main cost saver, via `cache_control`); Ollama has
    no equivalent mechanism, so it's simply included in the prompt on
    every call there — a documented no-op optimization, not a silent
    gap.
    """

    def generate_stream(self, prompt: str, temperature: float, chart_context: str) -> AsyncIterator[str]: ...
