"""How the ``etiqueta`` template shares out a slide and keeps all of its copy.

Gherkin: tests/features/etiqueta_template.feature
"""

from __future__ import annotations

import re
from dataclasses import replace
from itertools import pairwise, product
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import ImageFont

from rag_backend.application.services.carousel.nodes.export import (
    BilingualExportConfig,
    render_language,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template.etiqueta import (
    compositions,
    deck,
    library,
    type_fit,
)
from rag_backend.application.services.carousel_template.etiqueta.label import (
    LabelBox,
    LabelText,
    paper_label,
)
from rag_backend.domain.slide_objects import SLIDE_OBJECTS
from tests.support.etiqueta_deck import (
    deck_page,
    etiqueta_project,
    reference_slides,
    visual,
)
from tests.support.insurance_deployment import serve_insurance

from .carousel_refinement_helpers import make_refinement_service_with_mocks

_SECTION = re.compile(r'<section class="slide on-(\w+)"(.*?)</section>', re.DOTALL)
_ROOM = re.compile(r'data-room="(\d+)"')
_FOOTER_TOP = 1250
_GROUNDS = {"goiaba", "ceu", "louca", "mata"}


@pytest.fixture(autouse=True)
def _insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)


def _points(count: int) -> list[dict[str, str]]:
    return [{"title": f"Ponto {n}", "body": f"Nota {n}"} for n in range(count)]


def _sections(slides: list[SlideData]) -> list[tuple[str, str]]:
    return _SECTION.findall(deck_page(slides))


# Scenario: No copy is dropped
@pytest.mark.parametrize("index", [1, 2, 6])
@pytest.mark.parametrize("field", ["summary_points", "features"])
def test_a_slide_shows_its_paragraph_and_all_its_points(index: int, field: str) -> None:
    slides = reference_slides()
    slides[index] = replace(
        slides[index],
        body="O parágrafo do slide",
        summary_points=None,
        translation_en=None,
    )
    slides[index] = replace(slides[index], **{field: _points(4)})
    drawn = _sections(slides)[index][1]
    texts = ["O parágrafo do slide", *(f"Ponto {n}" for n in range(4))]
    assert [text for text in [*texts, "Nota 3"] if text not in drawn] == []


# Scenario: No copy is dropped
def test_the_opening_strip_is_shown_when_there_is_no_paragraph() -> None:
    slides = reference_slides()
    slides[0] = replace(slides[0], body="", tldr_strip="Leia em um minuto")
    assert "Leia em um minuto" in _sections(slides)[0][1]


# Scenario: No copy is dropped
def test_line_breaks_become_spaces() -> None:
    copy = compositions.copy_of({"heading": "Não\né", "body": " a \n\n b "})
    assert (copy.heading, copy.body) == ("Não é", "a b")


# Scenario: A list with near-limit points
@pytest.mark.parametrize("count", [1, 2, 3, 4])
@pytest.mark.parametrize("body", ["", "Uma frase que explica a lista inteira. " * 4])
def test_the_rows_of_a_list_end_above_the_footer(count: int, body: str) -> None:
    copy = compositions.SlideCopy(
        "Quem recebe o seguro é a pessoa escrita na apólice",
        body,
        (("T", "N"),) * count,
    )
    sheet = compositions.checklist_slide(copy)
    assert int(re.search(r"V(\d+)H64z", sheet)[1]) <= _FOOTER_TOP
    for drawn in (sheet, compositions.tags_slide(copy, ())):
        rooms = [int(room) for room in _ROOM.findall(drawn)]
        tops = [int(top) for top in re.findall(r"top:(\d+)px", drawn)]
        assert len(rooms) == count
        assert min(rooms) >= 90
        assert all(
            b - a >= room
            for (a, b), room in zip(pairwise(tops), rooms[1:], strict=True)
        )


# Scenario: A list with near-limit points
@pytest.mark.parametrize(
    "draw",
    [compositions.checklist_slide, lambda copy: compositions.tags_slide(copy, ())],
)
def test_a_list_has_one_size_and_shrinks_for_a_long_word(draw: object) -> None:
    def sizes(*titles: str) -> set[str]:
        copy = compositions.SlideCopy("H", "", tuple((t, "nota") for t in titles))
        return set(re.findall(r'<b style="font-size:(\d+)px', draw(copy)))

    short, long = sizes("Ache", "Leia"), sizes("Ache", "Inconstitucionalissimamente")
    assert len(short) == len(long) == 1
    assert int(long.pop()) < int(short.pop())


# Scenario: Long name on a label
@pytest.mark.parametrize("width", [180, 240, 392, 640])
def test_the_writing_stays_inside_the_labels_border(width: int) -> None:
    drawn = paper_label(LabelText(("Conceiçã",)), LabelBox(0, 0, width, 118))
    border = max(int(x) for x in re.findall(r'<rect class="\w+" x="(\d+)"', drawn))
    room = int(re.search(r'data-fit="(\d+)"', drawn)[1])
    assert (width - room) / 2 >= border + 6


# Scenario: Neighboring slides differ
def test_a_deck_full_of_lists_changes_its_layout() -> None:
    slides = reference_slides()
    for index in range(2, 6):
        slides[index] = replace(slides[index], features=_points(3))
    kinds = re.findall(r'data-composition="(\w+)"', deck_page(slides))
    assert not any(len(set(kinds[i : i + 3])) == 1 for i in range(len(kinds) - 2))


# Scenario: Neighboring slides differ
def test_grounds_differ_for_every_pair_of_objects() -> None:
    keys = [item.key for item in SLIDE_OBJECTS]
    slides = reference_slides()
    for pair in product(keys, keys):
        for index, key in zip((2, 3, 4, 5), pair * 2, strict=True):
            slides[index] = replace(slides[index], visual=visual(key))
        grounds = [ground for ground, _ in _sections(slides)]
        assert all(a != b for a, b in pairwise(grounds)), pair


# Scenario: Neighboring slides differ
def test_a_ground_moves_off_its_first_choice_only_when_it_must() -> None:
    assert deck.spread_grounds([("a", "b"), ("b", "a")]) == ["a", "b"]
    assert deck.spread_grounds([("a", "b"), ("a",), ("c", "a")]) == ["b", "a", "c"]
    assert deck.spread_grounds([("a",), ("a",)]) == ["a", "a"]
    assert deck.spread_grounds([]) == []


def test_every_object_reads_on_known_grounds() -> None:
    assert {ground for each in library.OBJECT_GROUNDS.values() for ground in each} <= (
        _GROUNDS
    )


# Scenario: A character the handwriting cannot draw
def test_the_hand_covers_every_character_a_label_may_have() -> None:
    font = ImageFont.truetype(
        str(Path(type_fit.__file__).parent / "fonts" / type_fit.HAND_FACE.filename), 40
    )
    missing = bytes(font.getmask("\uffff"))
    allowed = [*range(0x21, 0x7F), *range(0xA1, 0xAD), *range(0xAE, 0x100)]
    assert [chr(n) for n in allowed if bytes(font.getmask(chr(n))) == missing] == []


async def test_both_exports_are_told_which_template_drew_the_page(
    tmp_path: Path,
) -> None:
    export = AsyncMock()
    export.export_slides = AsyncMock(return_value=[])
    await render_language(
        BilingualExportConfig(
            project=etiqueta_project(),
            slides_data=reference_slides(),
            pt_html="",
            output_dir=tmp_path,
            export=export,
            pdf_builder=MagicMock(),
            language="en",
            html_content="",
        )
    )
    used = [item.kwargs["config"].template for item in export.export_slides.mock_calls]
    assert used == ["etiqueta", "etiqueta"]


# Scenario: A design change is asked for
async def test_a_css_change_is_refused_before_the_model_is_called(
    tmp_path: Path,
) -> None:
    agent, repo, export, _ = make_refinement_service_with_mocks()
    project = etiqueta_project()
    project.output_dir = str(tmp_path)
    repo.get_project_by_id = AsyncMock(return_value=project)
    agent._llm.generate = AsyncMock()
    with pytest.raises(ValueError, match="takes no design changes"):
        await agent.refine_carousel_design(project.id, "make it blue")
    agent._llm.generate.assert_not_awaited()
    export.export_slides.assert_not_awaited()
    assert list(tmp_path.iterdir()) == []
