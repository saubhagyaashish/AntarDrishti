"""Reference data tied to specific model names, not an env-tunable
business parameter — a plain Python constant, same treatment as
`nakshatra.py`'s `NAKSHATRA_NAMES`. Update when providers change pricing.

Ollama Cloud is subscription/quota-based (session limits reset every 5h,
weekly limits every 7 days per the plan they're on), not metered
per-token — there's no real marginal $ cost per call to report, so
`estimate_cost` returns `None` for it rather than inventing a number.
Anthropic pricing as of 2026-07 (Claude Platform docs): Sonnet 5 is at
introductory $2/$10 per million input/output tokens through
2026-08-31, standard $3/$15 after. Using the introductory rate since
that's what's actually in effect right now — revisit after that date.
"""

MODEL_PRICING: dict[tuple[str, str], tuple[float, float] | None] = {
    # (provider, model): (input $/1M tokens, output $/1M tokens), or
    # None if not meaningfully priced per-call.
    ("anthropic", "claude-haiku-4-5"): (1.00, 5.00),
    ("anthropic", "claude-sonnet-5"): (2.00, 10.00),  # introductory rate through 2026-08-31
    ("ollama", "gemma4:31b"): None,
    ("ollama", "glm-5.2"): None,
}


def estimate_cost(provider: str, model: str, input_tokens: int, output_tokens: int) -> float | None:
    rates = MODEL_PRICING.get((provider, model))
    if rates is None:
        return None
    input_rate, output_rate = rates
    return (input_tokens / 1_000_000) * input_rate + (output_tokens / 1_000_000) * output_rate
