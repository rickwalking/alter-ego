"""The chat stream carries the open call times to a visitor.

Gherkin: tests/features/chat_call_times_ae0686.feature
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from tests.integration.conversation_access_support import (
    CALLER_ANON,
    STREAM,
    call_endpoint,
    ownership_env,
    reset_rate_limits,
)
from tests.support.call_times import SCHEDULER_URL, STARTS

_TIMES = {"type": "call_times", "url": SCHEDULER_URL, "starts": list(STARTS)}


async def _answer(_ctx: object) -> AsyncIterator[dict[str, object]]:
    yield {"type": "token", "content": "Below."}
    yield _TIMES
    yield {"type": "complete", "content": "Below."}


# Scenario: A visitor asks for a call
@pytest.mark.asyncio
async def test_the_stream_sends_the_times_before_it_completes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from rag_backend.api.routes import chat_stream

    reset_rate_limits()
    agent = MagicMock(chat=_answer)
    async with ownership_env(tmp_path) as env:
        monkeypatch.setattr(chat_stream, "build_alter_ego_agent", lambda *_args: agent)
        async with env.client(CALLER_ANON) as visitor:
            created = await visitor.post("", json={"title": "Mine"})
            response = await call_endpoint(visitor, STREAM, created.json()["id"])
    events = [
        json.loads(line.removeprefix("data: "))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    assert [event["type"] for event in events] == ["token", "call_times", "complete"]
    assert events[1] == _TIMES
