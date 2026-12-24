"""A cancelled call gives its circuit breaker's probe back.

Feature: "Mais ideias" has time to answer
(tests/features/cover_prompt_ideas_time_ae0691.feature).
"""

from __future__ import annotations

import asyncio

import pytest

from rag_backend.infrastructure.config.llm_routing_constants import LLM_ROLE_FAST
from rag_backend.infrastructure.external.model_queue_chat_model import (
    ModelQueueChatModel,
)
from rag_backend.infrastructure.external.routed_chat_model import model_id_of
from rag_backend.infrastructure.llm.model_breaker import (
    BreakerRegistry,
    BreakerState,
    FailureClass,
)
from tests.unit.llm_fakes_ae0391 import FakeChat


class _Queue:
    """A queue of one slow model on a clock the test moves."""

    def __init__(self) -> None:
        now = [0.0]
        registry = BreakerRegistry(clock=lambda: now[0])
        slow = FakeChat(reply=lambda _prompt: "late", delay=30.0)
        self.model = ModelQueueChatModel(
            models=[slow], role=LLM_ROLE_FAST, timeout_seconds=60.0, registry=registry
        )
        self.breaker = registry.get(model_id_of(slow))
        self._now = now

    def open_until_probe(self) -> None:
        """Open the breaker, then pass its cooldown."""
        self.breaker.record_failure(FailureClass.QUOTA, "limit")
        self._now[0] = self.breaker.open_until


async def test_a_cancelled_probe_lets_the_next_call_probe() -> None:
    """Scenario: A cancelled probe does not block the model."""
    queue = _Queue()
    queue.open_until_probe()

    with pytest.raises(TimeoutError):
        await asyncio.wait_for(queue.model.ainvoke("ideas"), timeout=0.05)

    assert queue.breaker.state is BreakerState.HALF_OPEN
    assert queue.breaker.try_acquire()


async def test_a_cancelled_older_call_keeps_the_probe_of_another() -> None:
    """Scenario: A cancelled probe does not block the model."""
    queue = _Queue()
    older = asyncio.create_task(queue.model.ainvoke("ideas"))
    await asyncio.sleep(0.02)
    queue.open_until_probe()
    assert queue.breaker.try_acquire()

    older.cancel()
    with pytest.raises(asyncio.CancelledError):
        await older

    assert not queue.breaker.try_acquire()
