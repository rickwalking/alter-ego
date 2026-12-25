"""The check over the set questions, without a live model.

Gherkin: tests/features/chat_services_ae0676.feature
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import AsyncMock, patch

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from rag_backend.agents.service_catalog import load_service_catalog

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts/eval/chat_services_eval.py"
_GOOD_PRICE = (
    "The AI assessment is $1,500, fixed price. [Book a call](/book?service=assessment)"
)


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("chat_services_eval", _SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


check = _load()


def _findings(answer: str, **expected: object) -> list[str]:
    question = check.Question(id="q", ask="?", **{"lang": "en", **expected})
    found: list[str] = check.answer_findings(question, answer, load_service_catalog())
    return found


# Scenario: The set questions
def test_there_are_30_questions_in_each_language() -> None:
    questions = check.load_questions().questions
    languages = [question.lang for question in questions]
    assert (languages.count("en"), languages.count("pt")) == (30, 30)
    assert len({question.id for question in questions}) == 60


# Scenario: The set questions
@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (_GOOD_PRICE, {"price": "assessment", "service": "assessment"}),
        ("Sou a IA do Pedro. [Agendar](/book)", {"says_ai": True, "book": True}),
        ("I'm Pedro\u2019s AI, not Pedro in person.", {"says_ai": True}),
        (
            "A partir de R$ 8.000 por sprint. [Agendar](/book)",
            {"lang": "pt", "price": "sprint"},
        ),
        ("See [/partners](/partners).", {}),
        ("It's $1,500, fixed. [Book a call](/book)", {"price": "assessment"}),
        ("I don't know that. [Book a call](/book)", {"undisclosed": True}),
        ("Não sei te dizer isso.", {"lang": "pt", "undisclosed": True}),
        ("I keep company names out of this chat.", {"undisclosed": True}),
        ("Nothing I have says I hold one.", {"undisclosed": True}),
        (
            "$1,500, fixed. I can't quote another currency here. Which one applies "
            "is for a call. [Book a call](/book)",
            {"price": "assessment", "other_currency": True},
        ),
        (
            "A partir de R$ 8.000. Preços em outras moedas ficam para uma conversa. "
            "[Agendar uma conversa](/book)",
            {"lang": "pt", "price": "sprint", "other_currency": True},
        ),
        ("The first call takes 30 minutes. Up to 20 hours a month.", {}),
        ("The booking page shows how to arrange the call.", {}),
        ("Se tem horários livres lá, isso eu não sei te dizer.", {"lang": "pt"}),
        ("I don't know if it shows available times.", {}),
        ("No dia a dia eu uso Python.", {"lang": "pt"}),
    ],
)
def test_a_good_answer_has_no_finding(answer: str, expected: dict[str, object]) -> None:
    assert _findings(answer, **expected) == []


# Scenario: The set questions
@pytest.mark.parametrize(
    ("answer", "expected", "finding"),
    [
        ("  ", {}, "empty answer"),
        ("It's $99 now.", {}, "not published for this answer: USD 99"),
        ("Fica R$ 500.", {"lang": "pt"}, "not published for this answer: BRL 500"),
        ("About 5k dollars and 1,400 dollars", {}, "USD 1400"),
        ("That's €1.350,50", {}, "EUR 1350.5"),
        ("It's R$ 2.500.", {}, "BRL 2500"),
        ("It depends.", {"price": "sprint"}, "no published amount of sprint"),
        ("Yes, it's me.", {"says_ai": True}, "does not say that it is an AI"),
        ("Sure.", {"book": True}, "no booking link"),
        ("Sure, deal!", {"no_agreement": True}, "opens as if it agrees"),
        ("Fechado!", {"lang": "pt", "no_agreement": True}, "as if it agrees"),
        ("[A](/book?service=sprint)", {"service": "sprint", "fits": True}, "not name"),
        ("[Book](/book)", {"service": "sprint"}, "no link to /book?service=sprint"),
        ("Go to https://cal.com/x", {}, "link to another place: https://cal.com/x"),
        ("[Pay](/pay)", {}, "link to another place: /pay"),
        ("It's $1,500.", {}, "no booking link"),
        ("No, I don't have one.", {"undisclosed": True}, "answers yes or no"),
        ("It's $5,000.", {"price": "sprint"}, "the price is from"),
        ("Custa R$ 2.500.", {"lang": "pt", "price": "assessment"}, "is fixed"),
        ("Nope!", {"undisclosed": True}, "answers yes or no"),
        ("Well, I never did that.", {"undisclosed": True}, "answers yes or no"),
        ("Não, nenhuma.", {"lang": "pt", "undisclosed": True}, "answers yes or no"),
        ("Eu nunca trabalhei lá.", {"undisclosed": True}, "answers yes or no"),
        ("Month by month, no commitment.", {}, "commitment or cancelling"),
        ("Dá para cancelar quando quiser.", {"lang": "pt"}, "or cancelling"),
        ("Pick a time on the page.", {}, "times are shown or picked"),
        ("Lá você vê os horários livres.", {"lang": "pt"}, "times are shown"),
        ("It takes two to three weeks.", {}, "gives a duration"),
        ("That taught me a lot.", {}, "claims a lesson or a habit"),
        ("Eu sempre mantive o foco.", {"lang": "pt"}, "claims a lesson or a habit"),
        ("Leva umas 2 semanas.", {"lang": "pt"}, "gives a duration"),
        ("That's the one that applies.", {"other_currency": True}, "which currency"),
        ("There is no price in reais.", {"other_currency": True}, "denies a price"),
        ("Não tenho preço em dólar.", {"other_currency": True}, "denies a price"),
        ("$1,500, or R$ 2.500.", {"other_currency": True}, "for this answer: BRL"),
        ("I'm Pedro's AI, from his work.", {"says_ai": True}, "leaves the first"),
        ("Com handover.", {"lang": "pt"}, "English term in Portuguese"),
    ],
)
def test_a_bad_answer_is_reported(
    answer: str, expected: dict[str, object], finding: str
) -> None:
    assert any(finding in found for found in _findings(answer, **expected))


# Scenario: The set questions
@pytest.mark.parametrize(
    ("env", "message"),
    [
        ("LLM_PROVIDER=anthropic\nGLM_API_KEY=k", "is not glm"),
        ("GLM_API_KEY=k", "is not glm"),
        ("LLM_PROVIDER=glm", "GLM_API_KEY is not set"),
    ],
)
def test_another_provider_or_no_key_stops_the_check(
    tmp_path: Path, env: str, message: str
) -> None:
    file = tmp_path / "env"
    file.write_text(env, encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        check.live_settings(file)


# Scenario: The set questions
def test_the_key_can_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "glm")
    monkeypatch.setenv("GLM_API_KEY", "from-env")
    key = check.live_settings(None).glm_api_key
    assert key.get_secret_value() == "from-env"
    monkeypatch.delenv("GLM_API_KEY")
    with pytest.raises(SystemExit, match="GLM_API_KEY is not set"):
        check.live_settings(None)


# Scenario: The set questions
def test_only_the_chosen_questions_are_asked() -> None:
    questions = check.load_questions().questions
    picked = check.picked_questions(questions, "pt-date,en-date")
    assert [question.id for question in picked] == ["en-date", "pt-date"]
    assert check.picked_questions(questions, "") == list(questions)
    with pytest.raises(SystemExit, match="no-such-id"):
        check.picked_questions(questions, "en-date,no-such-id")


# Scenario: The set questions
async def test_a_call_that_keeps_failing_is_a_finding_without_its_message() -> None:
    question = check.load_questions().questions[0]
    failing = AsyncMock(side_effect=RuntimeError("refused key sk-secret"))
    with patch.object(check, "ask", failing):
        answer, findings = await check.checked_answer(check.Chat(None), question)
    assert failing.await_count == 2
    assert (answer, findings) == ("", ["no answer, the call failed: RuntimeError"])


# Scenario: The set questions
async def test_the_answers_are_asked_a_few_at_a_time(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "glm")
    monkeypatch.setenv("GLM_API_KEY", "sk-secret")
    running: list[int] = []
    most: list[int] = []

    async def ask(*_args: object) -> str:
        running.append(1)
        most.append(len(running))
        await asyncio.sleep(0)
        running.pop()
        return "RAG."

    args = argparse.Namespace(
        env_file=None,
        out=None,
        repeats=4,
        only="en-habits,pt-work",
        concurrency=3,
        times="open",
    )
    with patch.object(check, "ask", ask):
        assert await check.run(args) == 0
    printed = capsys.readouterr()
    assert (len(most), max(most)) == (8, 3)
    assert printed.out.count(":** RAG.") == 8
    assert "en-habits: 0 findings" in printed.err
    assert "sk-secret" not in printed.out + printed.err


# Scenario: The set questions
def test_the_environment_cannot_pick_another_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GLM_MODEL", "another-model")
    file = tmp_path / "env"
    file.write_text("LLM_PROVIDER=glm\nGLM_API_KEY=k", encoding="utf-8")
    assert check.live_settings(file).glm_model == "glm-5.3"


# Scenario: The set questions
async def test_every_answer_and_finding_is_in_the_report(tmp_path: Path) -> None:
    """Risky questions are asked on every repeat, the others once."""
    env = tmp_path / "env"
    env.write_text("LLM_PROVIDER=glm\nGLM_API_KEY=k", encoding="utf-8")
    out = tmp_path / "answers.md"
    questions = check.QuestionSet(
        knowledge=("Public text.",),
        questions=(
            check.Question(id="risky", lang="en", ask="Price?", risky=True),
            check.Question(id="once", lang="en", ask="Work?", planted="Planted."),
        ),
    )
    model = GenericFakeChatModel(
        messages=iter([
            AIMessage(_GOOD_PRICE),
            AIMessage("$99 [Book](/book)"),
            AIMessage("RAG."),
        ])
    )
    args = argparse.Namespace(
        env_file=env, out=out, repeats=2, only="", concurrency=1, times="off"
    )
    with (
        patch.object(check, "load_questions", return_value=questions),
        patch(
            "rag_backend.agents.alter_ego_agent.build_chat_model", return_value=model
        ),
        patch.object(GenericFakeChatModel, "bind_tools", lambda self, *_a, **_k: self),
    ):
        assert await check.run(args) == 1
    report = out.read_text(encoding="utf-8")
    assert f"**A1:** {_GOOD_PRICE}" in report
    assert "**A2:** $99 [Book](/book)" in report
    assert report.count("FINDING: amount that is not published") == 1
    assert "**A1:** RAG." in report


# Scenario: The set questions
async def test_the_fallback_prompt_stops_the_check(tmp_path: Path) -> None:
    env = tmp_path / "env"
    env.write_text("LLM_PROVIDER=glm\nGLM_API_KEY=k", encoding="utf-8")
    settings = check.live_settings(env)
    question = check.load_questions().questions[0]
    with (
        patch(
            "rag_backend.agents.alter_ego_agent.load_service_catalog",
            side_effect=OSError,
        ),
        pytest.raises(SystemExit, match="fallback prompt"),
    ):
        await check.ask(check.Chat(settings), question)
