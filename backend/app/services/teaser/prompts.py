"""Prompt templates are versioned files, not inline strings — same
pattern as `reading_generation/prompts.py`. No version needs to be
persisted anywhere here (unlike `ReadingRequest.prompt_version`) since
teaser content is disposable/cached-per-day, not a durable record that
needs to stay reproducible after a template changes.
"""

from functools import lru_cache
from pathlib import Path

from app.services.reading_generation.topics import TOPIC_GUIDANCE, ReadingTopic
from app.services.teaser.rashi import RASHI_NAMES

_PROMPTS_DIR = Path(__file__).parent / "prompts"

CURRENT_TEASER_PROMPT_VERSION = "teaser_v1"


@lru_cache
def _load_template(version: str) -> str:
    return (_PROMPTS_DIR / f"{version}.txt").read_text()


def build_teaser_prompt(sign: int, topic: ReadingTopic, version: str = CURRENT_TEASER_PROMPT_VERSION) -> str:
    template = _load_template(version)
    return template.format(sign_name=RASHI_NAMES[sign], topic=topic.value, topic_guidance=TOPIC_GUIDANCE[topic])
