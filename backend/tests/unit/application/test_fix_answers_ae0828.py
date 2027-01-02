"""The shorter texts are read from every shape a model answers in.

Gherkin: tests/features/cover_text_whole_ae0828.feature
"""

from __future__ import annotations

import pytest
from structlog.testing import capture_logs

from rag_backend.application.services.carousel.copy_budget_fit import (
    BudgetFitCommand,
    fit_slides_to_budgets,
)
from rag_backend.application.services.carousel.copy_budget_fit_llm import FitRequest
from rag_backend.application.services.carousel.fix_answers import (
    NO_FIXES,
    NO_JSON,
    UnreadableFixesError,
    parse_fixes,
)
from tests.unit.application.copy_budget_fit_fixtures_ae0588 import (
    EN_SENTENCES,
    POLICY_V4,
    PT_ANSWERS,
    PT_SENTENCES,
    content_slide,
    prose,
)

_ONE = '{"id": "1:pt:body", "text": " Curto. "}'
_TWO = '{"id": "1:en:body", "text": "Short."}'
_BOTH = {"1:pt:body": "Curto.", "1:en:body": "Short."}


# Scenario Outline: An answer in another shape is read
@pytest.mark.parametrize(
    ("answer", "fixes"),
    [
        (f'{{"fixes": [{_ONE}, {_TWO}]}}', _BOTH),
        (f'```json\n{{"fixes": [{_ONE}, {_TWO}]}}\n```', _BOTH),
        (f"[{_ONE}, {_TWO}]", _BOTH),
        (f"```json\n[{_ONE}, {_TWO}]\n```", _BOTH),
        (f'Here are the texts:\n{{"fixes": [{_ONE}, {_TWO}]}}\nDone.', _BOTH),
        (f"{_ONE}\n{_TWO}", _BOTH),
        (_ONE, {"1:pt:body": "Curto."}),
        ('{"fixes": {"1:pt:body": "Curto.", "n": 3}}', {"1:pt:body": "Curto."}),
        (f'{{"fixes": [{_ONE}, {{"id": "1:en:body", "te', {"1:pt:body": "Curto."}),
        (
            f'{{"fixes": [{_ONE}, "x", {{"id": 3, "text": "y"}}]}}',
            {"1:pt:body": "Curto."},
        ),
        ('{"fixes": []}', {}),
    ],
)
def test_every_complete_text_is_read(answer: str, fixes: dict[str, str]) -> None:
    assert parse_fixes(answer) == fixes


# Scenario: An answer nobody can read is asked for once more
@pytest.mark.parametrize(
    ("answer", "said"),
    [
        ("I cannot shorten this.", NO_JSON),
        ("", NO_JSON),
        ('{"fixes": "nope"}', NO_FIXES),
        ('{"texts": [1, 2]}', NO_FIXES),
        ("[1, 2]", NO_FIXES),
    ],
)
def test_an_answer_without_texts_says_why(answer: str, said: str) -> None:
    with pytest.raises(UnreadableFixesError, match=f"^{said}$"):
        parse_fixes(answer)


class _Answers:
    """A model that gives its answers in turn, and then the last one again."""

    def __init__(self, *answers: str) -> None:
        self.answers = answers
        self.calls = 0

    async def fit(self, request: FitRequest) -> dict[str, str]:
        self.calls += 1
        return parse_fixes(self.answers[min(self.calls, len(self.answers)) - 1])


def _command(fitter: _Answers, attempts: int = 2) -> BudgetFitCommand:
    slide = content_slide(3, pt_body=prose(PT_SENTENCES, 230), en_body=EN_SENTENCES[0])
    return BudgetFitCommand(
        slides=[slide],
        fitter=fitter,
        policy_version=POLICY_V4,
        max_attempts=attempts,
    )


# Scenario: An answer nobody can read is asked for once more
async def test_the_second_answer_is_used() -> None:
    good = f'{{"fixes": [{{"id": "3:pt:body", "text": "{PT_ANSWERS[0]}"}}]}}'
    fitter = _Answers("Sorry.", good)
    with capture_logs() as logs:
        outcome = await fit_slides_to_budgets(_command(fitter))
    assert fitter.calls == 2
    assert outcome.slides[0]["presentation_pt"]["body"] == PT_ANSWERS[0]
    failed = [each for each in logs if each["event"] == "copy_budget_fit_model_failed"]
    assert [(each["error"], each["answer"]) for each in failed] == [
        ("UnreadableFixesError", NO_JSON)
    ]


# Scenario: An answer nobody can read is asked for once more
@pytest.mark.parametrize("attempts", [1, 2])
async def test_it_is_never_asked_more_often(attempts: int) -> None:
    fitter = _Answers("Sorry.")
    command = _command(fitter, attempts)
    outcome = await fit_slides_to_budgets(command)
    assert fitter.calls == attempts
    assert outcome.slides == command.slides
