"""Prompt templates are versioned files, not inline strings — the
version string gets stored on `ReadingRequest` (4.5) so old readings
stay reproducible after a template changes.
"""

from functools import lru_cache
from pathlib import Path

from app.services.reading_generation.topics import TOPIC_GUIDANCE, ReadingTopic

_PROMPTS_DIR = Path(__file__).parent / "prompts"

CURRENT_NARRATIVE_PROMPT_VERSION = "narrative_v1"


@lru_cache
def _load_template(version: str) -> str:
    return (_PROMPTS_DIR / f"{version}.txt").read_text()


def build_narrative_prompt(topic: ReadingTopic, version: str = CURRENT_NARRATIVE_PROMPT_VERSION) -> str:
    template = _load_template(version)
    return template.format(topic=topic.value, topic_guidance=TOPIC_GUIDANCE[topic])
