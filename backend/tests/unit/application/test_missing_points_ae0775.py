"""Points a summary or closing slide still needs.

Feature: missing_points_ae0775.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.application.services.carousel.content_gate_repair import (
    FieldRepairRequest,
    GateRepairCommand,
    GateRepairOutcome,
    run_gate_repair,
)
from rag_backend.application.services.carousel.missing_points import (
    missing_point_requests,
    with_empty_points,
    without_empty_points,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    PROD_ANSWERS,
    FakeRepairer,
    prod_slides,
)

_POLICY = load_presentation_policy(POLICY_V4)
_WORDS = ("Um", "Dois", "Três")
_EN_WORDS = ("One", "Two", "Three")


def _payload(
    slides: list[dict[str, object]], index: int, locale: str
) -> dict[str, object]:
    slide = next(each for each in slides if each["slide_index"] == index)
    return cast(dict[str, object], slide[f"presentation_{locale}"])


def _points(
    slides: list[dict[str, object]], index: int, name: str, locale: str = "pt"
) -> list[dict[str, object]]:
    return cast(list[dict[str, object]], _payload(slides, index, locale)[name])


def _with_list(index: int, name: str, keep: int) -> list[dict[str, object]]:
    slides = prod_slides()
    for locale in ("pt", "en"):
        payload = _payload(slides, index, locale)
        payload[name] = _points(slides, index, name, locale)[:keep]
    return slides


def _answers(index: int, name: str) -> dict[str, str]:
    answers = dict(PROD_ANSWERS)
    for at, (word, english) in enumerate(zip(_WORDS, _EN_WORDS, strict=True)):
        place = f"{name}[{at}]"
        answers[f"{index}:pt:{place}.title"] = f"Ponto {word}"
        answers[f"{index}:pt:{place}.body"] = f"Este é o texto do ponto {word}."
        answers[f"{index}:en:{place}.title"] = f"Point {english}"
        answers[f"{index}:en:{place}.body"] = f"This is the text of point {english}."
    return answers


async def _repair(
    slides: list[dict[str, object]], repairer: FakeRepairer
) -> GateRepairOutcome:
    return await run_gate_repair(
        GateRepairCommand(slides=slides, repairer=repairer, policy_version=POLICY_V4)
    )


def _held(outcome: GateRepairOutcome) -> set[str]:
    return {each.code for each in outcome.report.violations if each.is_blocker}


@pytest.mark.unit
@pytest.mark.asyncio
class TestRepair:
    @pytest.mark.parametrize(
        ("index", "name", "code"),
        [
            (2, "summary_points", "summary_points_missing"),
            (6, "actions", "closing_actions_missing"),
        ],
    )
    async def test_the_points_are_written(
        self, index: int, name: str, code: str
    ) -> None:
        """Scenario: Missing summary points are written from what the carousel says"""
        outcome = await _repair(
            _with_list(index, name, 0), FakeRepairer(_answers(index, name))
        )
        titles = [each["title"] for each in _points(outcome.slides, index, name)]
        assert titles == ["Ponto Um", "Ponto Dois", "Ponto Três"]
        english = _points(outcome.slides, index, name, "en")
        assert [each["title"] for each in english] == [
            "Point One",
            "Point Two",
            "Point Three",
        ]
        assert all(each["icon_name"] for each in english)
        assert code not in _held(outcome)
        assert index in outcome.changed_indices

    async def test_only_the_missing_point_is_asked_for(self) -> None:
        """Scenario: Only the points that are missing are asked for"""
        slides = _with_list(6, "actions", 2)
        before = [each["title"] for each in _points(slides, 6, "actions")]
        repairer = FakeRepairer(_answers(6, "actions"))
        outcome = await _repair(slides, repairer)
        asked = {each for each in repairer.calls[0] if each.endswith(".title")}
        assert "6:pt:actions[2].title" in asked
        assert "6:pt:actions[2].body" in repairer.calls[0]
        assert not asked & {"6:pt:actions[0].title", "6:pt:actions[1].title"}
        titles = [each["title"] for each in _points(outcome.slides, 6, "actions")]
        assert titles == [*before, "Ponto Três"]

    async def test_a_point_nobody_wrote_is_taken_out(self) -> None:
        """Scenario: A point nobody wrote is taken out again"""
        slides = _with_list(2, "summary_points", 0)
        outcome = await _repair(slides, FakeRepairer(fail=True))
        assert _points(outcome.slides, 2, "summary_points") == []
        assert "summary_points_missing" in _held(outcome)

    async def test_a_complete_list_gets_no_point(self) -> None:
        """Scenario: A complete list gets no new points"""
        repairer = FakeRepairer()
        outcome = await _repair(prod_slides(), repairer)
        assert not any("[3]" in each for call in repairer.calls for each in call)
        assert len(_points(outcome.slides, 2, "summary_points")) == 3

    async def test_the_request_carries_what_the_carousel_says(self) -> None:
        repairer = FakeRepairer({})
        await _repair(_with_list(2, "summary_points", 0), repairer)
        request: FieldRepairRequest = repairer.requests[0]
        target = next(
            each
            for each in request.targets
            if each.target_id == "2:pt:summary_points[0].body"
        )
        words = " ".join(target.problems)
        assert "body of point 1" in words
        assert "Points there already: none" in words
        assert str(_payload(prod_slides(), 3, "pt")["heading"]) in words


@pytest.mark.unit
class TestPlaces:
    def test_steps_among_the_features_count(self) -> None:
        slides = _with_list(6, "actions", 2)
        payload = _payload(slides, 6, "pt")
        payload["features"] = [{"title": "Passo", "body": "Faça isto."}]
        slide = next(each for each in slides if each["slide_index"] == 6)
        assert with_empty_points(slide, _POLICY) == slide
        assert missing_point_requests([slide], _POLICY, {}) == []

    def test_a_slide_of_another_kind_stays(self) -> None:
        slide = prod_slides()[2]
        assert with_empty_points(slide, _POLICY) == slide

    def test_half_a_point_asks_for_the_other_half(self) -> None:
        slides = _with_list(2, "summary_points", 3)
        _points(slides, 2, "summary_points")[1]["body"] = " "
        fields = [each.field for each in missing_point_requests(slides, _POLICY, {})]
        assert fields == ["summary_points[1].body"]

    def test_a_list_that_was_not_there_goes_away_again(self) -> None:
        slides = _with_list(2, "summary_points", 0)
        for locale in ("pt", "en"):
            del _payload(slides, 2, locale)["summary_points"]
        opened = [with_empty_points(each, _POLICY) for each in slides]
        assert len(_points(opened, 2, "summary_points")) == 3
        assert without_empty_points(opened, slides) == slides

    def test_written_points_are_kept(self) -> None:
        slides = _with_list(2, "summary_points", 1)
        opened = [with_empty_points(each, _POLICY) for each in slides]
        kept = without_empty_points(opened, slides)
        assert kept == slides

    def test_a_long_slide_is_cut_at_a_word(self) -> None:
        slides = _with_list(2, "summary_points", 0)
        _payload(slides, 3, "pt")["body"] = "palavra " * 100
        opened = [with_empty_points(each, _POLICY) for each in slides]
        message = missing_point_requests(opened, _POLICY, {})[0].message
        said = message.split("[3] ")[1].split(" [4]")[0]
        assert len(said) <= 220
        assert said.endswith("palavra")
