"""Only the pictures a person asked for are drawn again.

Gherkin: tests/features/picture_scope_ae0747.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.picture_wish_round import (
    decide_pictures,
    reviews_pictures,
)
from rag_backend.application.services.carousel.picture_wishes import (
    details_of,
    direction_of,
    round_of,
    wishes_of,
    with_round,
    with_wishes,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.picture_wish import PictureWish, PictureWishToRead
from tests.unit.application.test_picture_failures_ae0741 import _Studio

pytestmark = pytest.mark.unit

NUMBERS = tuple(range(1, 8))
STATE = {
    "current_phase": "images",
    "image_assets": [f"/out/images/slide_{number}.jpg" for number in NUMBERS],
    "localized_slides": [
        {"slide_index": number, "presentation_pt": {"heading": f"H{number}"}}
        for number in range(1, 10)
    ],
}


class _Designer:
    """Answers with the given wish and remembers what was asked."""

    def __init__(self, answer: PictureWish | Exception) -> None:
        self.read_picture_wish = AsyncMock(side_effect=[answer])

    @property
    def request(self) -> PictureWishToRead:
        request = self.read_picture_wish.await_args.args[0]
        assert isinstance(request, PictureWishToRead)
        return request


def _revise(text: str, *ticked: int, action: str = "revise") -> ResumeWorkflowInput:
    return ResumeWorkflowInput(
        project_id="p",
        action=action,
        reviewer_id="r",
        feedback=text,
        structured_feedback={"picture_slides": list(ticked)} if ticked else None,
    )


async def _decided(
    project: CarouselProject,
    params: ResumeWorkflowInput,
    answer: PictureWish | Exception | None = None,
) -> dict[str, object]:
    """What the page is told about the pictures after a decision."""
    designer = _Designer(answer or PictureWish())
    updates = await decide_pictures(designer, (params, STATE), project)
    answers = updates["round_answers"]
    assert isinstance(answers, dict)
    told = answers.get("images") or {}
    return {key: told[key] for key in ("outcome", "said", "slides") if key in told}


@pytest.fixture
async def ready(tmp_path: Path) -> tuple[_Studio, CarouselProject]:
    studio = _Studio(tmp_path)
    project = studio.carousel(*NUMBERS)
    project.custom_visual_details = "Cores escuras. Slide 7 com gente."
    await studio.make_pictures(project)
    studio.made.clear()
    return studio, project


def _drawn(studio: _Studio) -> list[str]:
    names = sorted(path.stem.removeprefix("slide_") for path in studio.made)
    studio.made.clear()
    return names


# Scenario: Only the named slides are drawn again
# Scenario: The picture that was replaced is kept
# Scenario: An old wish goes to its slide
async def test_only_the_named_pictures_are_drawn(
    ready: tuple[_Studio, CarouselProject],
) -> None:
    studio, project = ready
    images = Path(str(project.output_dir)) / "images"
    before = {path.name: path.read_bytes() for path in images.glob("*.jpg")}
    wish = PictureWish(
        pictures={3: "um cadeado", 5: "moedas"}, misplaced={1: frozenset({7})}
    )
    told = await _decided(project, _revise("no 3 um cadeado, no 5 moedas"), wish)
    assert told == {"outcome": "changed", "said": "", "slides": [3, 5]}

    await studio.make_pictures(project)
    assert _drawn(studio) == ["3", "5"]
    assert sorted(path.name[:8] for path in (images / "earlier").iterdir()) == [
        "slide_3-",
        "slide_5-",
    ]
    assert (images / "slide_7.jpg").read_bytes() == before["slide_7.jpg"]
    details = project.custom_visual_details
    assert details_of(details, 1) == "Cores escuras."
    assert details_of(details, 3) == "Cores escuras.. um cadeado"
    assert wishes_of(details)[7] == "Slide 7 com gente"


# Scenario: A slide is drawn once in a round
async def test_a_round_draws_each_slide_once(
    ready: tuple[_Studio, CarouselProject],
) -> None:
    studio, project = ready
    wish = PictureWish(pictures={2: "azul", 3: "verde"}, misplaced={1: frozenset({7})})
    await _decided(project, _revise("2 azul, 3 verde"), wish)
    studio.refused.add("slide_3.jpg")
    with pytest.raises(RuntimeError, match="1 of 7"):
        await studio.make_pictures(project)
    assert _drawn(studio) == ["2"]
    studio.refused.clear()
    await studio.make_pictures(project)
    assert _drawn(studio) == ["3"]
    await studio.make_pictures(project)
    assert await _decided(project, _revise("", action="approve")) == {}
    assert round_of(project.custom_visual_details) is None
    await studio.make_pictures(project)
    assert _drawn(studio) == []


# Scenario: An earlier wording draws again
async def test_going_back_to_an_earlier_wish_draws(
    ready: tuple[_Studio, CarouselProject],
) -> None:
    studio, project = ready
    for note in ("azul", "verde", "azul"):
        await _decided(project, _revise(note, 4), PictureWish(pictures={4: note}))
        await studio.make_pictures(project)
        assert _drawn(studio) == ["4"]


# Scenario: Only the named slides are drawn again
async def test_a_lost_file_is_drawn_even_when_it_was_not_asked_for(
    ready: tuple[_Studio, CarouselProject],
) -> None:
    studio, project = ready
    await _decided(project, _revise("azul", 4), PictureWish(pictures={4: "azul"}))
    (Path(str(project.output_dir)) / "images" / "slide_6.jpg").unlink()
    await studio.make_pictures(project)
    assert _drawn(studio) == ["4", "6"]


# Scenario: The ticked slides decide
async def test_the_ticks_win_over_the_text() -> None:
    project = CarouselProject(topic="T", audience="A", niche="N")
    read = PictureWish(pictures={2: "azul", 3: "azul"}, said="Só uma.")
    told = await _decided(project, _revise("mais azul", 4, 3), read)
    assert told == {"outcome": "partly", "said": "Só uma.", "slides": [3, 4]}
    assert wishes_of(project.custom_visual_details) == {3: "azul", 4: "mais azul"}


# Scenario: The ticks and the words name different slides
async def test_other_slides_in_the_words_are_asked_about(
    ready: tuple[_Studio, CarouselProject],
) -> None:
    studio, project = ready
    read = PictureWish(said="Slide 3 ou slide 5?")
    told = await _decided(project, _revise("muda o 5", 3), read)
    assert told == {"outcome": "question", "said": "Slide 3 ou slide 5?", "slides": []}
    await studio.make_pictures(project)
    assert _drawn(studio) == []


async def test_a_tick_without_a_picture_draws_nothing() -> None:
    project = CarouselProject(topic="T", audience="A", niche="N")
    told = await _decided(
        project, _revise("todas azuis", 9), PictureWish(pictures={1: "azul"})
    )
    assert told["outcome"] == "question"
    drawn = round_of(project.custom_visual_details)
    assert drawn is not None
    assert drawn.slides == frozenset()


# Scenario: A wish nobody can place draws nothing
async def test_a_wish_without_a_place_asks_back(
    ready: tuple[_Studio, CarouselProject],
) -> None:
    studio, project = ready
    told = await _decided(project, _revise("não gostei"), PictureWish(said="Qual?"))
    assert told == {"outcome": "question", "said": "Qual?", "slides": []}
    await studio.make_pictures(project)
    assert _drawn(studio) == []


# Scenario: The designer does not answer
@pytest.mark.parametrize(
    ("text", "ticked", "slides"),
    [
        ("slide 3 azul", (), [3]),
        ("slide 3 azul", (5,), [5]),
        ("não gostei", (), []),
        ("slide 9 azul", (), []),
    ],
)
async def test_without_the_designer_the_numbers_count(
    text: str, ticked: tuple[int, ...], slides: list[int]
) -> None:
    project = CarouselProject(topic="T", audience="A", niche="N")
    project.custom_visual_details = "Escuro\n@slides 3: sem texto"
    told = await _decided(project, _revise(text, *ticked), RuntimeError("down"))
    assert told["slides"] == slides
    if slides == [3]:
        known = wishes_of(project.custom_visual_details)
        assert known == {3: "sem texto. slide 3 azul"}


async def test_a_number_that_no_slide_has_is_told() -> None:
    """A slide without a picture exists, slide 99 does not."""
    project = CarouselProject(topic="T", audience="A", niche="N")
    for pictures, outcome in (({2: "azul"}, "partly"), ({}, "question")):
        designer = _Designer(PictureWish(pictures=pictures))
        given = (_revise("2, slide 9 e slide 99 azuis"), STATE)
        answer = (await decide_pictures(designer, given, project))["round_answers"]
        assert isinstance(answer, dict)
        told = answer["images"]
        assert (told["unknown"], told["outcome"]) == ([99], outcome)


async def test_the_designer_sees_only_slides_with_a_picture() -> None:
    project = CarouselProject(topic="T", audience="A", niche="N")
    project.custom_visual_details = "Escuro. Sem texto.\n@slides 3: gato\n@round a: 3"
    designer = _Designer(PictureWish())
    drafts = [{"slide_index": 2, "image_prompt": "um gato"}, "x", {"title": "y"}]
    state = {**STATE, "slide_drafts": drafts}
    await decide_pictures(designer, (_revise(" oi "), state), project)
    assert designer.request == PictureWishToRead(
        wish="oi",
        slides={number: f"H{number}" for number in NUMBERS},
        known={3: "gato"},
        scenes={2: "um gato"},
        direction=("Escuro.", "Sem texto."),
    )


async def test_every_slide_counts_when_no_picture_is_listed() -> None:
    project = CarouselProject(topic="T", audience="A", niche="N")
    designer = _Designer(PictureWish())
    state = {"localized_slides": [{"presentation_pt": None}, "x", {"slide_index": 5}]}
    await decide_pictures(designer, (_revise("oi"), state), project)
    assert designer.request.slides == {1: "", 5: ""}


@pytest.mark.parametrize("state", [None, {}, {"current_phase": "content"}])
def test_other_reviews_are_not_about_pictures(state: dict[str, object] | None) -> None:
    assert not reviews_pictures(state)
    assert reviews_pictures(STATE)


async def test_an_approval_leaves_an_untouched_direction() -> None:
    project = CarouselProject(topic="T", audience="A", niche="N")
    project.custom_visual_details = " as typed "
    await _decided(project, _revise("", action="approve"))
    assert project.custom_visual_details == " as typed "


def test_the_lines_of_the_details() -> None:
    details = with_wishes("Escuro", PictureWish(pictures={7: "uma\npessoa", 2: "b"}))
    assert details == "Escuro\n@slides 2: b\n@slides 7: uma pessoa"
    assert direction_of(details) == ("Escuro",)
    assert details_of(details, 7) == "Escuro. uma pessoa"
    assert details_of(details, 1) == "Escuro"
    assert details_of(None, 1) is None
    assert details_of(" as typed ", 1) == " as typed "
    alone = with_wishes(None, PictureWish(pictures={10: "azul"}))
    assert (details_of(alone, 10), details_of(alone, 1)) == ("azul", "")
    assert with_round(None, None) == ""


def test_an_older_line_for_several_slides_is_read() -> None:
    details = "Escuro\n@slides 3,7: sem texto\n@slides 7: gente"
    assert wishes_of(details) == {3: "sem texto", 7: "sem texto. gente"}


# Scenario: The texts are changed while the pictures are reviewed
async def test_a_wish_for_other_texts_is_not_read_as_one_for_pictures(
    ready: tuple[_Studio, CarouselProject],
) -> None:
    _, project = ready
    await _decided(project, _revise("slide 2 azul"), PictureWish(pictures={2: "azul"}))
    assert round_of(project.custom_visual_details) is not None
    sent_back = replace(
        _revise("Outro título no slide 3"),
        structured_feedback={"target_phase": "content"},
    )
    assert await _decided(project, sent_back) == {}
    assert round_of(project.custom_visual_details) is None
    assert wishes_of(project.custom_visual_details) == {2: "azul"}
