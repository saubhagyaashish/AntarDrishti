"""API-level tests for the Free Teaser Tier (PROJECT.md §6/§8, Phase
7). Runs against the isolated test DB/Redis. The narrative LLM call is
stubbed (same monkeypatch pattern as other suites) so the hard gate
below tests the actual thing at risk — the Redis lock's "compute once"
guarantee under real concurrency — without depending on a live LLM
call's latency/cost.
"""

import asyncio

import pytest
from httpx import AsyncClient

from app.services.teaser import service as teaser_service_module


class _FakeNarrativeClient:
    """Records how many times it was actually invoked — the hard gate
    below asserts this stays at 1 under N concurrent requests for the
    same (sign, topic), proving the lock dedupes the LLM call itself,
    not just the cache write."""

    def __init__(self, call_count: list[int]):
        self._call_count = call_count

    async def generate_stream(self, prompt: str, temperature: float, chart_context: str):
        self._call_count[0] += 1
        my_call_number = self._call_count[0]
        # A real await point, matching how a real network call would
        # actually yield control back to the event loop mid-flight —
        # widens the race window so concurrent requests genuinely
        # interleave instead of running the fake serially by accident.
        await asyncio.sleep(0.05)
        yield f"teaser content, generation #{my_call_number}"


@pytest.fixture
def fake_teaser_client(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    call_count = [0]
    monkeypatch.setattr(teaser_service_module, "get_teaser_client", lambda settings: _FakeNarrativeClient(call_count))
    return call_count


async def test_teaser_requires_no_auth(client: AsyncClient, fake_teaser_client: list[int]):
    response = await client.get("/teaser/0/general")
    assert response.status_code == 200
    body = response.json()
    assert body["sign"] == 0
    assert body["sign_name"] == "Mesha (Aries)"
    assert body["topic"] == "general"
    assert body["content"]


async def test_teaser_invalid_sign_rejected(client: AsyncClient, fake_teaser_client: list[int]):
    response = await client.get("/teaser/12/general")
    assert response.status_code == 422

    response = await client.get("/teaser/-1/general")
    assert response.status_code == 422


async def test_teaser_invalid_topic_rejected(client: AsyncClient, fake_teaser_client: list[int]):
    response = await client.get("/teaser/0/not-a-real-topic")
    assert response.status_code == 422


async def test_teaser_concurrent_requests_generate_exactly_once(client: AsyncClient, fake_teaser_client: list[int]):
    """Hard gate: 10 concurrent requests for the same (sign, topic) must
    all receive identical content, and the underlying LLM client must
    have been invoked exactly once — proving the Redis lock actually
    prevents duplicate generation under real concurrency, the same
    discipline as Phase 3's double-spend gate."""
    responses = await asyncio.gather(*(client.get("/teaser/3/marriage") for _ in range(10)))

    assert all(r.status_code == 200 for r in responses)
    contents = {r.json()["content"] for r in responses}
    assert len(contents) == 1, f"expected identical content across all responses, got {contents}"
    assert fake_teaser_client[0] == 1, f"expected exactly 1 generation, got {fake_teaser_client[0]}"


async def test_teaser_different_sign_topic_pairs_are_independent(client: AsyncClient, fake_teaser_client: list[int]):
    first = await client.get("/teaser/1/career")
    second = await client.get("/teaser/2/career")

    assert first.json()["content"] != second.json()["content"]
    assert fake_teaser_client[0] == 2
