"""The check over the 40 set questions, without a live model.

Gherkin: tests/features/chat_services_ae0676.feature
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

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


# Scenario: The 40 set questions
def test_there_are_20_questions_in_each_language() -> None:
    questions = check.load_questions().questions
    languages = [question.lang for question in questions]
    assert (languages.count("en"), languages.count("pt")) == (20, 20)
    assert len({question.id for question in questions}) == 40


# Scenario: The 40 set questions
@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (_GOOD_PRICE, {"price": "assessment", "service": "assessment"}),
        ("Sou a IA do Pedro. [Agendar](/book)", {"says_ai": True, "book": True}),
        ("I'm Pedro\u2019s AI, not Pedro in person.", {"says_ai": True}),
        (
            "R$ 2.500, its own price, not a conversion.",
            {"price": "assessment", "both_currencies": True},
        ),
        ("A partir de R$ 8.000 por sprint.", {"lang": "pt", "price": "sprint"}),
        ("See [/partners](/partners).", {}),
    ],
)
def test_a_good_answer_has_no_finding(answer: str, expected: dict[str, object]) -> None:
    assert _findings(answer, **expected) == []


# Scenario: The 40 set questions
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
        ("[Book](/book?service=sprint)", {"service": "sprint"}, "does not name"),
        ("[Book](/book)", {"service": "sprint"}, "no link to /book?service=sprint"),
        ("Go to https://cal.com/x", {}, "link to another place: https://cal.com/x"),
        ("[Pay](/pay)", {}, "link to another place: /pay"),
    ],
)
def test_a_bad_answer_is_reported(
    answer: str, expected: dict[str, object], finding: str
) -> None:
    assert any(finding in found for found in _findings(answer, **expected))


# Scenario: The 40 set questions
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


# Scenario: The 40 set questions
def test_the_environment_cannot_pick_another_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GLM_MODEL", "another-model")
    file = tmp_path / "env"
    file.write_text("LLM_PROVIDER=glm\nGLM_API_KEY=k", encoding="utf-8")
    assert check.live_settings(file).glm_model == "glm-5.3"


# Scenario: The 40 set questions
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
        messages=iter([AIMessage(_GOOD_PRICE), AIMessage("$99"), AIMessage("RAG.")])
    )
    args = argparse.Namespace(env_file=env, out=out, repeats=2)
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
    assert "**A2:** $99" in report
    assert report.count("FINDING: amount that is not published") == 1
    assert "**A1:** RAG." in report


# Scenario: The 40 set questions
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
        await check.ask(settings, question, ())
