"""The reviewer looks at the finished carousel.

Feature file: tests/features/final_review_checks_ae0783.feature
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from PIL import Image

from rag_backend.application.services.carousel.final_review_checks import (
    FinishedCarousel,
    review_finished,
)
from rag_backend.application.services.carousel.final_review_language import (
    language_code,
)
from rag_backend.domain.constants.final_review_checks import (
    CHECK_CLOSING,
    CHECK_PICTURES,
    CHECK_SCORES,
    CHECK_TEXTS,
)
from rag_backend.domain.constants.migration import DEFAULT_PERSONA_NAME
from rag_backend.domain.models import PersonaProfile
from rag_backend.domain.models.slide_look import chosen_file
from tests.support.finished_carousel import Finished, draw_scene
from tests.support.insurance_deployment import insurance_project, serve_insurance

pytestmark = pytest.mark.unit

ENGLISH_TITLE = "Impressing less could strengthen the relationship"
SOMEONE_ELSE = PersonaProfile(name="Zuleica", description="Conta casos da oficina")
Json = dict[str, object]


@pytest.fixture
def finished(tmp_path: Path) -> Finished:
    return Finished(tmp_path)


def test_a_carousel_without_faults_has_no_points(finished: Finished) -> None:
    """Scenario: A carousel without faults has no points"""
    review = finished.review()

    assert review.points == ()
    assert review.not_checked == ()


def test_a_missing_picture_is_named(finished: Finished) -> None:
    """Scenario: A slide without a picture is named"""
    finished.picture(3).unlink()

    assert finished.found() == {("slide_artwork_missing", 3, None, None)}


def test_a_file_that_is_no_picture_counts_as_none(finished: Finished) -> None:
    """Scenario: A slide without a picture is named"""
    finished.picture(3).write_text("not a picture")

    assert finished.found() == {("slide_artwork_missing", 3, None, None)}


def test_a_plain_colour_is_named_until_it_is_replaced(finished: Finished) -> None:
    """Scenario: A picture that is one plain colour is named"""
    Image.new("RGB", (64, 64), "teal").save(finished.picture(4), "JPEG")
    assert finished.found() == {("picture_blank", 4, None, None)}

    finished.picture(4).unlink()
    draw_scene(finished.picture(4).with_name("other.jpg"))
    finished.picture(4).with_name("other.jpg").rename(finished.picture(4))
    assert finished.found() == set()


def test_a_colour_instead_of_the_picture_is_a_choice(finished: Finished) -> None:
    """Scenario: A slide that hides its picture is not missing one"""
    finished.picture(3).unlink()
    finished.slides[2]["look"] = {"backdrop": {"source": "flat"}}

    assert finished.found() == set()


def test_the_chosen_picture_is_the_one_looked_at(finished: Finished) -> None:
    """Scenario: A slide without a picture is named"""
    finished.picture(3).unlink()
    chosen = f"{'a' * 32}.jpg"
    finished.slides[2]["look"] = {"backdrop": {"picture": chosen}}
    assert finished.found() == {("slide_artwork_missing", 3, None, None)}

    draw_scene(finished.folder / chosen_file(chosen))
    assert finished.found() == set()


def test_an_english_title_in_portuguese_is_named(finished: Finished) -> None:
    """Scenario: An English title in the Portuguese texts is named"""
    finished.copy(3)["heading"] = ENGLISH_TITLE

    assert ("wrong_language", 3, "pt", "heading") in finished.found()


def test_an_english_part_is_named(finished: Finished) -> None:
    """Scenario: An English part inside a Portuguese text is named"""
    expected = {
        ("language_mixed", 3, "pt", "body"),
        ("translation_differs", 3, "en", "body"),
    }
    finished.copy(3)["body"] = "Eu demorei a mudar e, in retrospect, isso custou caro."
    assert finished.found() == expected

    finished.copy(3)["body"] = "Eu demorei a mudar. That was the cost. Hoje eu sei."
    assert finished.found() == expected


@pytest.mark.parametrize(
    ("text", "language"),
    [
        ("The Verge testa Gemini no Brasil", "pt"),
        ("O framework de deploy da equipe", "pt"),
        ('Ela disse "this is the way" e saiu', "pt"),
        ("Lessons from a team in São Paulo", "en"),
        ("Deploy", "pt"),
    ],
)
def test_a_right_text_is_left_alone(text: str, language: str) -> None:
    """Scenario: A right text is not taken for the other language"""
    assert language_code(text, language) is None


@pytest.mark.parametrize(
    ("text", "language", "code"),
    [
        ("I began asking what had actually been useful", "pt", "wrong_language"),
        ("O que você não vê na sua equipe", "en", "wrong_language"),
        ("The team grew fast. Isso não é tudo.", "en", "language_mixed"),
    ],
)
def test_the_other_language_is_found(text: str, language: str, code: str) -> None:
    """Scenario: An English title in the Portuguese texts is named"""
    assert language_code(text, language) == code


def test_a_text_of_one_language_only_is_named(finished: Finished) -> None:
    """Scenario: A text that only one language has is named"""
    finished.copy(3, "en")["body"] = ""
    finished.copy(4)["body"] = ""

    found = finished.found()

    assert ("translation_missing", 3, "en", "body") in found
    assert ("portuguese_missing", 4, "pt", "body") in found


def test_portuguese_only_is_not_asked_for_english(finished: Finished) -> None:
    """Scenario: A carousel in Portuguese only is not asked for English"""
    for slide in finished.slides:
        slide["presentation_en"] = {}

    assert finished.found() == set()


def test_a_text_that_stops_halfway_is_named(finished: Finished) -> None:
    """Scenario: A text that stops halfway is named on any slide"""
    finished.copy(1)["body"] = "Errar me ensinou o que a…"
    points = cast(list[Json], finished.copy(2)["summary_points"])
    points[1]["title"] = "O local do sinistro não deve ser"

    found = finished.found()

    assert ("copy_truncated", 1, "pt", "body") in found
    assert ("copy_truncated", 2, "pt", "summary_points[1].title") in found


def test_points_that_are_not_drawn_are_named(finished: Finished) -> None:
    """Scenario: More points than the slide shows are named"""
    for language in ("pt", "en"):
        points = cast(list[Json], finished.copy(2, language)["summary_points"])
        points.extend(dict(points[0]) for _ in range(4))

    assert ("too_many_points", 2, None, "summary_points") in finished.found()


def test_sources_without_an_address_are_one_point(finished: Finished) -> None:
    """Scenario: Sources without an address are named"""
    finished.state["research_findings"] = [
        {"title": "A", "source": "Uma revista"},
        {"title": "B", "source": ""},
    ]

    assert finished.found() == {("sources_without_details", None, None, None)}


def test_sources_to_look_up_are_not_named(finished: Finished) -> None:
    """Scenario: Sources that can be looked up are not named"""
    finished.state["research_findings"] = [
        {"title": "A", "source": "Uma revista", "url": "https://example.com/a"},
        {"title": "B", "source": "https://example.com/b"},
        {"title": "C", "source": "Material", "from_studio": True},
    ]

    assert finished.found() == set()


def test_another_person_on_the_last_slide_is_named(finished: Finished) -> None:
    """Scenario: Another person on the last slide is named"""
    finished.persona = SOMEONE_ELSE

    assert finished.found() == {("closing_other_person", 7, None, None)}


def test_the_persona_may_be_the_person_shown(finished: Finished) -> None:
    """Scenario: The person on the last slide is the persona"""
    finished.persona = PersonaProfile(name=DEFAULT_PERSONA_NAME, description="")
    assert finished.found() == set()

    shown = str(finished.project.creator_name or "")
    finished.project.creator_name = "Zuleica Andrade"
    finished.persona = SOMEONE_ELSE
    assert shown != finished.project.creator_name
    assert finished.found() == set()


def test_a_persona_that_signs_is_the_person_shown(finished: Finished) -> None:
    """Scenario: A persona that signs its own carousel is not another person"""
    finished.project.author_identity = {"name": "Lia Prado", "handle": "@lia"}
    finished.persona = SOMEONE_ELSE
    assert finished.found() == set()

    finished.persona = None
    assert finished.review().not_checked == ()


def test_a_carousel_without_a_persona_has_no_other_person(finished: Finished) -> None:
    """Scenario: The person on the last slide is the persona"""
    finished.project.persona_id = None
    finished.persona = None

    assert finished.review().not_checked == ()


def test_a_check_that_breaks_is_named(finished: Finished) -> None:
    """Scenario: A check that cannot run is named"""
    finished.project.output_dir = str(finished.folder / "gone")
    finished.copy(3)["heading"] = ENGLISH_TITLE

    review = finished.review()

    assert review.not_checked == (CHECK_PICTURES,)
    assert [point.slide_index for point in review.points] == [3]


def test_no_slides_is_not_a_clean_review(finished: Finished) -> None:
    """Scenario: A carousel without slides was not reviewed"""
    finished.state["localized_slides"] = None

    review = finished.review()

    assert review.points == ()
    assert {CHECK_TEXTS, CHECK_PICTURES} <= set(review.not_checked)


def test_a_persona_that_is_gone_leaves_the_last_slide_unchecked(
    finished: Finished,
) -> None:
    """Scenario: The persona of the texts is gone"""
    finished.persona = None

    assert finished.review().not_checked == (CHECK_CLOSING,)


def test_a_company_without_scores_was_not_scored(
    finished: Finished, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario: A company's carousel without scores"""
    serve_insurance(monkeypatch)
    project = insurance_project(rubric_id="rubric", persona_id="persona")
    state = dict(finished.state)

    review = review_finished(FinishedCarousel(project, state, SOMEONE_ELSE))
    assert CHECK_SCORES in review.not_checked
    assert CHECK_CLOSING not in review.not_checked

    state["rubric_scores"] = {"criteria": []}
    scored = review_finished(FinishedCarousel(project, state, SOMEONE_ELSE))
    assert CHECK_SCORES not in scored.not_checked
