"""The chat shows open call times as data and never writes one itself.

Gherkin: tests/features/chat_call_times_ae0686.feature
"""

from __future__ import annotations

import re
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage

from rag_backend.agents.alter_ego_agent import AlterEgoAgent
from rag_backend.agents.chat_knowledge import (
    OWNER_KNOWLEDGE,
    PUBLIC_KNOWLEDGE,
    ChatKnowledge,
    KnowledgeScope,
    live_chat_scope,
)
from rag_backend.agents.prompts.registry import get_system_prompt
from rag_backend.api.dependencies import agents as agent_builders
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.call_times import CallTimesLookup
from tests.support.call_times import SCHEDULER_URL, STARTS, fixed_lookup
from tests.support.scripted_chat_model import ScriptedChatModel

pytestmark = pytest.mark.unit

_BUILD_MODEL = "rag_backend.agents.alter_ego_agent.build_chat_model"
_ANSWER = "The open times are below."


def _wants_times(service: str) -> AIMessage:
    call = {"name": "show_call_times", "args": {"service": service}, "id": service}
    return AIMessage(content="", tool_calls=[call])


def _agent(model: object, lookup: CallTimesLookup | None) -> AlterEgoAgent:
    with patch(_BUILD_MODEL, return_value=model):
        return AlterEgoAgent(
            settings=MagicMock(spec=Settings),
            retriever=AsyncMock(),
            message_repository=AsyncMock(),
            document_repository=AsyncMock(),
            knowledge=ChatKnowledge(call_times=lookup),
        )


async def _turn(
    model: ScriptedChatModel, lookup: CallTimesLookup
) -> list[dict[str, object]]:
    stream = _agent(model, lookup)._chat_stream(
        "Can we have a call?", uuid4(), [], persist_messages=False
    )
    return [event async for event in stream]


def _prompt(lookup: CallTimesLookup | None) -> str:
    agent = AlterEgoAgent.__new__(AlterEgoAgent)
    agent._call_times = lookup
    return agent._load_system_prompt()


# Scenario: A visitor asks for a call
# Scenario: The model never sees a time
async def test_the_times_follow_the_answer_and_skip_the_model() -> None:
    model = ScriptedChatModel(
        replies=[_wants_times("sprint"), AIMessage(content=_ANSWER)]
    )
    events = await _turn(model, fixed_lookup())
    assert events == [
        {"type": "token", "content": _ANSWER},
        {
            "type": "call_times",
            "url": f"{SCHEDULER_URL}?service=sprint",
            "starts": list(STARTS),
        },
        {"type": "complete", "content": _ANSWER},
    ]
    assert len(model.seen) == 2
    assert "now shown to the visitor" in model.seen[1]
    assert STARTS[0] not in model.seen[1]
    assert "12:00" not in model.seen[1]


# Scenario: A visitor asks for a call
async def test_only_the_last_lookup_of_an_answer_is_sent() -> None:
    model = ScriptedChatModel(
        replies=[
            _wants_times("unsure"),
            _wants_times("partner"),
            AIMessage(content=_ANSWER),
        ],
        seen=[],
    )
    events = await _turn(model, fixed_lookup())
    urls = [event["url"] for event in events if event["type"] == "call_times"]
    assert urls == [f"{SCHEDULER_URL}?service=partner"]


# Scenario: Cal.com gives no times
async def test_without_open_times_nothing_is_sent() -> None:
    model = ScriptedChatModel(
        replies=[_wants_times("sprint"), AIMessage(content="See the page.")]
    )
    events = await _turn(model, fixed_lookup(()))
    assert [event["type"] for event in events] == ["tool_result", "token", "complete"]
    assert "There are no times to show" in model.seen[1]


# Scenario: A signed-in user or an answer that is not streamed
def test_only_the_live_chat_of_a_visitor_shows_times() -> None:
    assert live_chat_scope(PUBLIC_KNOWLEDGE, None).shows_call_times is True
    assert live_chat_scope(PUBLIC_KNOWLEDGE, uuid4()) == PUBLIC_KNOWLEDGE
    assert live_chat_scope(OWNER_KNOWLEDGE, uuid4()) == OWNER_KNOWLEDGE
    assert not PUBLIC_KNOWLEDGE.shows_call_times


# Scenario: A signed-in user or an answer that is not streamed
# Scenario: A company deployment
@pytest.mark.parametrize(
    ("scope", "lookup", "offered"),
    [
        (live_chat_scope(PUBLIC_KNOWLEDGE, None), fixed_lookup(), True),
        (live_chat_scope(PUBLIC_KNOWLEDGE, None), None, False),
        (PUBLIC_KNOWLEDGE, fixed_lookup(), False),
    ],
)
def test_the_builder_adds_the_lookup_for_a_visitor(
    scope: KnowledgeScope, lookup: CallTimesLookup | None, offered: bool
) -> None:
    container = MagicMock()
    container.call_times.return_value = lookup
    with patch(_BUILD_MODEL, return_value=ScriptedChatModel(replies=[])):
        agent = agent_builders.build_alter_ego_agent(MagicMock(), container, scope)
    names = [tool.name for tool in agent._build_tools()]
    assert ("show_call_times" in names) is offered
    assert ("use `show_call_times` first" in agent._load_system_prompt()) is offered


# Scenario: The rules of the chat with open times
@pytest.mark.parametrize("lookup", [None, fixed_lookup()])
def test_both_forms_of_the_prompt_forbid_times_bookings_and_personal_data(
    lookup: CallTimesLookup | None,
) -> None:
    prompt = _prompt(lookup)
    assert 'version: "6.0.0"' in prompt
    assert "{%" not in prompt
    assert "Never write, guess, confirm or rule out a day, a date, an hour" in prompt
    assert "you never say that one is booked, reserved or confirmed" in prompt
    assert "You never ask for a name, an email address or a phone number." in prompt
    assert not re.search(r"\b\d{1,2}:\d{2}\b", prompt)


# Scenario: The rules of the chat with open times
def test_with_times_the_chat_looks_them_up_before_it_answers() -> None:
    prompt = _prompt(fixed_lookup())
    assert "use `show_call_times` first, every time" in prompt
    assert "booked only after they confirm it on Cal.com" in prompt
    assert "When it says that there are no times to show" in prompt
    assert "You can't show times in this chat" not in prompt


# Scenario: No scheduler link is configured
def test_without_a_lookup_the_chat_links_to_the_booking_page() -> None:
    prompt = _prompt(None)
    assert "You can't show times in this chat" in prompt
    assert "Never name a scheduling tool" in prompt
    assert "Cal.com" not in prompt
    assert "show_call_times" not in prompt


# Scenario: The rules of the chat with open times
def test_v5_stays_loadable_for_rollback() -> None:
    with patch("rag_backend.agents.alter_ego_agent.ALTER_EGO_PROMPT_VERSION", "v5"):
        prompt = _prompt(None)
    assert 'version: "5.0.0"' in prompt
    assert "CALLS AND TIMES" not in get_system_prompt("alter_ego", version="v5")


# Scenario: Cal.com gives no times
def test_with_the_fallback_prompt_no_times_are_offered() -> None:
    with patch(
        "rag_backend.agents.alter_ego_agent.load_service_catalog", side_effect=OSError
    ):
        agent = _agent(ScriptedChatModel(replies=[]), fixed_lookup())
        names = [tool.name for tool in agent._build_tools()]
    assert "show_call_times" not in names
