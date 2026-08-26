from app.core.config import Settings
from app.services.llm.anthropic_client import AnthropicExtractionClient, AnthropicNarrativeClient
from app.services.llm.ollama_client import OllamaExtractionClient, OllamaNarrativeClient
from app.services.llm.protocols import ExtractionClient, NarrativeClient


def get_extraction_client(settings: Settings) -> ExtractionClient:
    if settings.llm.extraction_provider == "ollama":
        return OllamaExtractionClient(settings)
    return AnthropicExtractionClient(settings)


def get_narrative_client(
    settings: Settings, *, provider: str | None = None, model: str | None = None
) -> NarrativeClient:
    provider = provider or settings.llm.narrative_provider
    if provider == "ollama":
        return OllamaNarrativeClient(settings, model=model)
    return AnthropicNarrativeClient(settings, model=model)


def get_teaser_client(settings: Settings) -> NarrativeClient:
    """Phase 7 — Free Teaser Tier: same `NarrativeClient` abstraction as
    paid reading generation, but pinned to `teaser_provider`/
    `*_teaser_model` — independent of whatever `narrative_provider` is
    configured, so the free tier always stays on the cheapest option."""
    provider = settings.llm.teaser_provider
    model = settings.llm.ollama_teaser_model if provider == "ollama" else settings.llm.anthropic_teaser_model
    return get_narrative_client(settings, provider=provider, model=model)
