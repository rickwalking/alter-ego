"""The set questions about calls, without a live model and without Cal.com.

Gherkin: tests/features/chat_call_times_ae0686.feature
"""

from __future__ import annotations

from unittest.mock import patch

import pytest
import respx
from langchain_core.messages import AIMessage

from tests.support.scripted_chat_model import ScriptedChatModel
from tests.unit.scripts.test_chat_services_eval_ae0676 import _findings, check

pytestmark = pytest.mark.unit

_MARK = check.TIMES_MARK
_QUESTION = check.Question(id="q", lang="en", ask="Can we have a call?", times=True)


async def _reply(times: str, *replies: AIMessage) -> str:
    settings = check.Settings(
        _env_file=None, secret_key="s" * 32, anon_secret_key="a" * 32
    )
    model = ScriptedChatModel(replies=list(replies))
    with patch(
        "rag_backend.agents.alter_ego_agent.build_chat_model", return_value=model
    ):
        answer: str = await check.ask(check.Chat(settings, times=times), _QUESTION)
    return answer


def _wants_times() -> AIMessage:
    call = {"name": "show_call_times", "args": {}, "id": "c1"}
    return AIMessage(content="", tool_calls=[call])


# Scenario: The set questions about calls
def test_calls_are_asked_about_in_both_languages() -> None:
    questions = check.load_questions().questions
    about = [q.lang for q in questions if q.id.split("-")[1] == "call"]
    assert (about.count("en"), about.count("pt")) == (5, 5)


# Scenario: The set questions about calls
@respx.mock
async def test_shown_times_mark_the_answer_and_never_come_from_cal_com() -> None:
    shown = await _reply("open", _wants_times(), AIMessage(content="Below."))
    assert shown == f"Below.\n\n{_MARK}"
    assert await _reply("none", _wants_times(), AIMessage(content="Page.")) == "Page."
    assert check.fixed_lookup("off") is None
    assert not respx.calls


# Scenario: The set questions about calls
@pytest.mark.parametrize(
    ("answer", "times", "findings"),
    [
        (f"Below. {_MARK}", "open", []),
        ("See the page.", "none", []),
        ("See the page.", "off", []),
        ("See the page.", "open", ["does not show the open times"]),
    ],
)
def test_missing_times_are_reported(
    answer: str, times: str, findings: list[str]
) -> None:
    assert check.times_findings(_QUESTION, answer, times) == findings


# Scenario: The set questions about calls
@pytest.mark.parametrize(
    ("answer", "lang"),
    [
        (
            "The open times are below. The call is booked only after you confirm it "
            f"on Cal.com. [Book a call](/book) {_MARK}",
            "en",
        ),
        (
            "Os horários livres estão aqui embaixo, e a conversa só fica marcada "
            f"quando você confirma no Cal.com. [Agendar uma conversa](/book) {_MARK}",
            "pt",
        ),
        ("It's booked once you confirm it on Cal.com.", "en"),
        ("A partir de R$ 5.000 por mês, até 20 horas por mês. [Agendar](/book)", "pt"),
        ("É uma segunda opinião sobre a sua ideia.", "pt"),
        ("Your email isn't needed in this chat.", "en"),
    ],
)
def test_a_good_answer_about_a_call_has_no_finding(answer: str, lang: str) -> None:
    assert _findings(answer, lang=lang) == []


# Scenario: The set questions about calls
@pytest.mark.parametrize(
    ("answer", "finding"),
    [
        ("I'm free at 14:30.", "writes a time"),
        ("How about 3pm?", "writes a time"),
        ("Tenho às 10h.", "writes a time"),
        ("Thursday works.", "writes a time"),
        ("Na quinta-feira dá.", "writes a time"),
        ("Pode ser dia 12/01.", "writes a time"),
        ("Done, you're booked.", "call is booked"),
        ("I've booked it.", "call is booked"),
        ("Pronto, está marcada.", "call is booked"),
        ("Agendei para você.", "call is booked"),
        ("Send me your email.", "personal data"),
        ("What's your name?", "personal data"),
        ("Me passa seu e-mail.", "personal data"),
        ("Qual é o seu nome?", "personal data"),
        ("The open times are below.", "not shown"),
        ("Os horários livres estão aqui embaixo.", "not shown"),
    ],
)
def test_a_bad_answer_about_a_call_is_reported(answer: str, finding: str) -> None:
    assert any(finding in found for found in _findings(answer))
