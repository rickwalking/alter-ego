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


async def test_a_cancelled_probe_lets_the_next_call_probe() -> None:
    """Scenario: A cancelled probe does not block the model."""
    now = [0.0]
    registry = BreakerRegistry(clock=lambda: now[0])
    slow = FakeChat(reply=lambda _prompt: "late", delay=30.0)
    queue = ModelQueueChatModel(
        models=[slow], role=LLM_ROLE_FAST, timeout_seconds=60.0, registry=registry
    )
    breaker = registry.get(model_id_of(slow))
    breaker.record_failure(FailureClass.QUOTA, "limit")
    now[0] = breaker.open_until

    with pytest.raises(TimeoutError):
        await asyncio.wait_for(queue.ainvoke("ideas"), timeout=0.05)

    assert breaker.state is BreakerState.HALF_OPEN
    assert breaker.try_acquire()
