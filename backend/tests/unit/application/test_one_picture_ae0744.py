"""A wish for one picture draws that one, and the others stay.

Gherkin: tests/features/one_picture_ae0744.feature
"""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_backend.application.services.carousel.named_slides import read_named_slides
from rag_backend.application.services.carousel.picture_wishes import (
    details_of,
    with_wish,
)
from rag_backend.application.services.carousel.revision_scope import revision_scope
from tests.unit.application.test_picture_failures_ae0741 import _Studio

pytestmark = pytest.mark.unit

ONLY_SEVEN = (
    "Davi, só o slide 7: quero uma pessoa jogando um arquivo no lixo, em vez da "
    "página. As outras imagens estão ótimas, não mexa nelas."
)
NUMBERS = tuple(range(2, 9))


@pytest.fixture
def studio(tmp_path: Path) -> _Studio:
    return _Studio(tmp_path)


# Scenario: Only the named slide is drawn again
# Scenario: The picture that was replaced is kept
async def test_only_the_named_picture_is_drawn_again(studio: _Studio) -> None:
    project = studio.carousel(*NUMBERS)
    project.custom_visual_details = "Cores escuras"
    await studio.make_pictures(project)
    images = Path(str(project.output_dir)) / "images"
    before = {path.name: path.read_bytes() for path in images.glob("*.jpg")}
    studio.made.clear()

    project.custom_visual_details = with_wish(project.custom_visual_details, ONLY_SEVEN)
    await studio.make_pictures(project)

    assert [path.name for path in studio.made] == ["slide_7.jpg"]
    (earlier,) = (images / "earlier").iterdir()
    assert earlier.name.startswith("slide_7-")
    assert earlier.read_bytes() == before["slide_7.jpg"]


# Scenario: A wish without a slide goes to all pictures
async def test_a_general_wish_changes_all(studio: _Studio) -> None:
    project = studio.carousel(*NUMBERS)
    await studio.make_pictures(project)
    studio.made.clear()
    project.custom_visual_details = with_wish(None, "cores mais quentes")
    await studio.make_pictures(project)
    assert len(studio.made) == len(NUMBERS)


# Scenario: A later wish keeps the earlier ones
def test_each_slide_reads_its_own_wishes() -> None:
    details = with_wish("Cores escuras", "slide 7: uma\npessoa")
    details = with_wish(details, "slides 3 e 7 sem texto")
    details = with_wish(details, "mais luz")
    assert details_of(details, 2) == "Cores escuras. mais luz"
    assert details_of(details, 3) == "Cores escuras. mais luz. slides 3 e 7 sem texto"
    assert details_of(details, 7) == (
        "Cores escuras. mais luz. slide 7: uma pessoa. slides 3 e 7 sem texto"
    )


def test_a_wish_alone_and_no_wish_at_all() -> None:
    alone = with_wish(None, "slide 10 azul")
    assert details_of(alone, 10) == "slide 10 azul"
    assert details_of(alone, 1) == ""
    assert details_of(None, 1) is None
    assert details_of(" as typed ", 1) == " as typed "


def test_only_slides_to_leave_alone_changes_the_others() -> None:
    details = with_wish(None, "mais luz, mas não mexa nos slides 1 e 2")
    assert [n for n in range(1, 11) if details_of(details, n)] == list(range(3, 11))


# Scenario: Slides to leave alone are left alone
@pytest.mark.parametrize(
    ("note", "wanted", "kept"),
    [
        (ONLY_SEVEN, {7}, set()),
        ("Slides 1, 5 e 8. Não mexa nos slides 2, 3 e 4", {1, 5, 8}, {2, 3, 4}),
        ("slides 2 e 3 não mexa", set(), {2, 3}),
        ("slide 7, não mexa nos outros", {7}, set()),
        ("mude o slide 7, não mexa no título", {7}, set()),
        ("não mude o texto do slide 7, só a imagem", {7}, set()),
        ("mude a imagem 3 sem mudar a imagem 4", {3}, {4}),
        ("mantenha o slide 3 como está", set(), {3}),
        ("mantenha o slide 3 mais curto", {3}, set()),
        ("As imagens 2 e 3 estão boas, não mexa nelas", set(), {2, 3}),
        ("O slide 7 está bom, mas falta uma pessoa", {7}, set()),
        ("Keep the tone, but change slide 3", {3}, set()),
        ("Don't touch slides 1-3; redo image 4", {4}, {1, 2, 3}),
        ("não mexa em nada, só no slide n. 5", {5}, set()),
        ("Slide 2 mais curto. Não mexa no slide 2 em inglês", {2}, set()),
    ],
)
def test_the_slides_of_a_note(note: str, wanted: set[int], kept: set[int]) -> None:
    named = read_named_slides([note])
    assert (named.wanted, named.kept) == (wanted, kept)


# Scenario: A revision of the texts leaves alone what it is told to
@pytest.mark.parametrize(
    ("notes", "scope"),
    [
        (["Slides 1 e 5. Não mexa nos slides 2, 3 e 4"], {1, 5}),
        (["Mais curto. Não mexa nos slides 2 e 3"], {1, 4, 5}),
        (["Não mexa no slide 12"], {1, 2, 3, 4, 5}),
        (["Mais curto"], None),
    ],
)
def test_the_scope_of_a_text_revision(notes: list[str], scope: set[int] | None) -> None:
    slides = [{"slide_index": number} for number in range(1, 6)]
    state = {"localized_slides": slides, "slide_drafts": slides}
    assert revision_scope(state, notes) == scope
