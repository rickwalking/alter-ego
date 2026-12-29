"""What a design family draws, and who gets one.

Gherkin: tests/features/slide_design_families_ae0792.feature
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import replace
from itertools import pairwise
from types import SimpleNamespace

import pytest

from rag_backend.api.routes.carousels.slide_editor_fit import worked_on
from rag_backend.application.services.carousel.image_artwork import takes_full_pictures
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
    SlideKind,
)
from rag_backend.application.services.carousel_template.families.reading import (
    family_slides,
)
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
    drawn_template,
    family_of,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Face,
    Room,
    Type,
    fit,
)
from rag_backend.domain.constants.visual_templates import (
    FAMILY_TEMPLATES,
    TEMPLATE_NEON_SHELL,
)
from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.domain.slide_fonts import font_address
from rag_backend.modules.slide_editor.public import SlideWork
from tests.support.family_deck import (
    CHOSEN,
    CHOSEN_NAME,
    KINDS,
    DeckCase,
    draw_family,
    family_deck,
    family_project,
)

_COMPOSITION = re.compile(r'data-composition="([\w-]+)"')
_EDITED = re.compile(r'data-edit="([^"]+)"')
_SIZE = re.compile(r'<h2 class="\w+ title"[^>]*font-size:(\d+)px')
_FACE = Type(Face("Knewave", 400, "knewave-400.json"), 0.95, 170, 60)

_ANY_SIZE = re.compile(r"font-size:(\d+)px")
_SMALLEST, _SMALLEST_SOURCE = 34, 24
_REAL = DeckCase(real=True)
_SOURCE = "Associação Brasileira das Indústrias de Biscoitos e Massas AB"

every_family = pytest.mark.parametrize("family", sorted(FAMILIES))


def _slides(page: str) -> list[str]:
    return page.split('<div class="ig-post">')[1:]


def _drawn(family: str, deck: list[object] | None = None, **project: object) -> str:
    """The page of a short deck, with changes to its project."""
    return run_design(
        replace(family_project(family), **project),
        deck or family_deck(DeckCase()),
        template=CarouselTemplateBuilder(),
    )


# Scenario: Nobody gets a family without asking
def test_without_a_choice_the_studio_draws() -> None:
    project = replace(family_project("cartaz_de_feira"), visual_template=None)
    assert family_of(project) is None
    assert drawn_template(project) == TEMPLATE_NEON_SHELL
    page = run_design(
        project, family_deck(DeckCase()), template=CarouselTemplateBuilder()
    )
    assert "data-family" not in page
    assert "data-composition" not in page


# Scenario: A person picks a family for one carousel
def test_every_offered_name_has_a_family() -> None:
    assert set(FAMILIES) == FAMILY_TEMPLATES
    assert all(name == family.name for name, family in FAMILIES.items())


# Scenario: A person picks a family for one carousel
@every_family
def test_the_family_draws_its_carousel(family: str) -> None:
    page = draw_family(family, DeckCase())
    assert f'data-family="{family}"' in page
    assert all(
        font_address(name).replace("&", "&amp;") in page
        for name in FAMILIES[family].fonts
    )
    assert "Neon" not in page
    assert not takes_full_pictures(family_project(family))


# Scenario: Every kind of slide has its composition
@every_family
def test_slides_of_a_kind_take_turns(family: str) -> None:
    page = draw_family(family, DeckCase())
    names = _COMPOSITION.findall(page.partition("<body>")[2])
    assert len(names) == KINDS
    assert page.count('<div class="ig-slide-inner"') == KINDS
    assert len(set(names[2:5])) == 3
    assert names[1] != names[5]
    assert all(one != other for one, other in pairwise(names))


# Scenario: Every kind of slide has its composition
@every_family
@pytest.mark.parametrize("kind", list(SlideKind))
def test_an_empty_slide_is_drawn(family: str, kind: SlideKind) -> None:
    drawn = FAMILIES[family].draw(FamilySlide(kind))
    assert drawn.composition
    assert "None" not in drawn.markup


# Scenario: Every text is edited on the slide
@every_family
@pytest.mark.parametrize("language", ["pt", "en"])
def test_every_text_has_its_path(family: str, language: str) -> None:
    case = DeckCase(language)
    wanted: list[set[str]] = []
    for slide in family_deck(case):
        paths = {"heading"} if slide.heading else set()
        paths |= {"body"} if slide.body else set()
        for name in ("features", "summary_points"):
            for at, _ in enumerate(getattr(slide, name) or []):
                paths |= {f"{name}[{at}].title", f"{name}[{at}].body"}
        for at, _ in enumerate(slide.stats or []):
            paths |= {f"stats[{at}].value", f"stats[{at}].label"}
        paths |= {"closing_line"} if slide.closing_line else set()
        wanted.append(paths)
    steps = [dict.fromkeys(paths, 0) for paths in wanted]
    page = draw_family(family, replace(case, sizes=steps), editing=True)
    found = [set(_EDITED.findall(slide)) for slide in _slides(page)]
    assert [paths - seen for paths, seen in zip(wanted, found, strict=True)] == [
        set()
    ] * KINDS


_LOOK: Mapping[str, object] = {
    "backdrop": {"source": "picture", "picture": CHOSEN_NAME, "zoom": 150},
    "shade": {"color": "#112233", "strength": 50},
    "label": {"pt": "Receita", "en": "Recipe", "color": "#23180f"},
    "colors": {"accent": "#0f6b3c"},
    "moves": {"heading": {"x": 12, "y": 34}, "features[1]": {"x": 5, "y": 6}},
    "parts": {"features[0]": {"boxes": "#abcdef"}},
}


# Scenario: What a person changed is drawn
@every_family
def test_the_look_of_a_slide_is_drawn(family: str) -> None:
    page = draw_family(family, DeckCase(look=_LOOK))
    steps = _slides(page)[5]
    assert f'<img src="{CHOSEN}"' in steps
    assert 'data-look="6"' in steps
    assert '<div class="look-label">Receita</div>' in steps
    assert "--moved:'heading'" in steps
    for rule in ("scale(1.5)", "--accent: #0f6b3c", "#abcdef", "translate:"):
        assert rule in steps
    assert "slide-presentation::before" in steps
    assert steps.count('class="feature-item"') == 4


# Scenario: What a person changed is drawn
@every_family
def test_a_background_gets_a_place_where_no_picture_was_made(family: str) -> None:
    flat = {"backdrop": {"source": "flat", "color": "#224466"}}
    bare = draw_family(family, DeckCase(pictures=False))
    styled = draw_family(family, DeckCase(pictures=False, look=flat))
    assert 'class="slide-artwork"' not in bare.partition("<body>")[2]
    slides = _slides(styled)
    assert all('class="slide-artwork"' in slide for slide in slides[:-1])
    assert "--text: " not in slides[2]


# Scenario: A text asked larger grows as far as it fits
@every_family
@pytest.mark.parametrize(("step", "grows"), [(3, True), (-3, False)])
def test_a_title_follows_the_asked_size(family: str, step: int, *, grows: bool) -> None:
    long = DeckCase(longest=True)
    plain = _SIZE.findall(draw_family(family, long))
    asked = replace(long, sizes=[{"heading": step}] * KINDS)
    changed = _SIZE.findall(draw_family(family, asked))
    pairs = list(zip(map(int, plain), map(int, changed), strict=True))
    assert len(pairs) > KINDS // 2
    if grows:
        assert all(now >= was for was, now in pairs)
        return
    assert any(now < was for was, now in pairs)


# Scenario: The longest texts fit
def test_a_text_takes_the_largest_size_that_fits() -> None:
    short = fit("Bolo", _FACE, Room(900, 400))
    assert (short.size, short.lines, short.fits) == (170, 1, True)
    long = fit("Bolo de fubá " * 6, _FACE, Room(900, 400))
    assert long.fits
    assert long.height <= 400
    assert 60 <= long.size < 170
    none = fit("Bolo de fubá " * 90, _FACE, Room(900, 400))
    assert (none.size, none.fits) == (60, False)
    assert fit("", _FACE, Room(900, 400)).height == 0
    whole = fit("R$ 1.000", replace(_FACE, wrap=False), Room(300, 400))
    assert (whole.lines, whole.fits) == (1, True)


# Scenario: The longest texts fit
def test_a_letter_nobody_measured_counts_as_the_widest() -> None:
    face = _FACE.face
    assert face.width("\N{CJK UNIFIED IDEOGRAPH-4E00}") == face.width("W")


# Scenario: No text is too small for a phone
@every_family
@pytest.mark.parametrize("case", [DeckCase(longest=True, list_body=True), _REAL])
def test_no_text_to_read_is_too_small(family: str, case: DeckCase) -> None:
    slides = _slides(draw_family(family, replace(case, source=_SOURCE)))
    for slide in slides[:-1]:
        texts, _, _ = slide.partition(_SOURCE)
        sizes = [int(each) for each in _ANY_SIZE.findall(texts)]
        *read, source = sizes
        assert min(read) >= _SMALLEST
        assert source >= _SMALLEST_SOURCE


# Scenario: The source of a slide has a place
@every_family
@pytest.mark.parametrize(("language", "lead"), [("pt", "Fonte:"), ("en", "Source:")])
def test_every_slide_shows_its_source(family: str, language: str, lead: str) -> None:
    slides = _slides(draw_family(family, DeckCase(language, source=_SOURCE)))
    assert [f"{lead} {_SOURCE}<" in slide for slide in slides] == [True] * 8 + [False]
    assert lead not in draw_family(family, DeckCase(language))


# Scenario: The source of a slide has a place
def test_the_source_is_read_from_the_slide() -> None:
    stored = {"number": "2", "type": "content", "heading": "a", "source_line": _SOURCE}
    project = family_project("cartaz_de_feira")
    assert family_slides(project, [stored], "pt")[0].source == _SOURCE


# Scenario: The source of a slide has a place
@every_family
@pytest.mark.parametrize(("language", "label"), [("pt", "Museu"), ("en", "Museum")])
def test_a_cited_source_is_drawn_and_edited(
    family: str, language: str, label: str
) -> None:
    citation = {"source_id": "S2", "label": "Museu", "label_en": "Museum"}
    first, second, *rest = family_deck(DeckCase(language))
    offered = {language: {"source_line": 0}}
    cited = replace(second, citation=citation, text_sizes=offered)
    page = run_design(
        replace(family_project(family), language=language),
        [first, cited, *rest],
        template=CarouselTemplateBuilder(),
        language=language,
        editing=True,
    )
    assert [f">{label}<" in slide for slide in _slides(page)] == [
        slide == 2 for slide in range(1, KINDS + 1)
    ]
    assert page.count('data-edit="source_line"') == 1


# Scenario: A text the pipeline wrote too long is named when its slide is approved
@pytest.mark.parametrize(
    ("family", "looked_at"), [(None, set()), ("cartaz_de_feira", {1, 2})]
)
def test_an_approval_looks_at_what_the_family_drew(
    family: str | None, looked_at: set[int]
) -> None:
    slides = tuple(SlideWork(index, texts={}, sizes={}) for index in (1, 2))
    project = replace(family_project("cartaz_de_feira"), visual_template=family)
    deck = SimpleNamespace(project=project, current=SimpleNamespace(slides=slides))
    assert worked_on(SimpleNamespace(deck=deck), slides) == looked_at


# Scenario: The last slide is signed by who signs the carousel
@every_family
@pytest.mark.parametrize(
    ("field", "shown"),
    [
        ("creator_name", "Dona Célia"),
        ("creator_handle", "@donacelia.bolos"),
        ("creator_avatar_url", "images/face.jpg"),
    ],
)
def test_the_last_slide_is_signed(family: str, field: str, shown: str) -> None:
    signed = _slides(_drawn(family))[-1]
    assert shown in signed
    assert shown not in _slides(_drawn(family, **{field: None}))[-1]


# Scenario: The last slide is signed by who signs the carousel
@every_family
def test_a_persona_with_nothing_leaves_no_trace(family: str) -> None:
    nobody = {
        "creator_name": None,
        "creator_handle": None,
        "creator_avatar_url": None,
        "author_identity": {"version": 1, "name": "Ana"},
    }
    last = _slides(_drawn(family, **nobody))[-1]
    assert ">Ana</div>" in last
    assert not any(
        each in last for each in ("closing-avatar", ' handle"', ' site"', "@")
    )


# Scenario: The credit of a photo has a place
@every_family
def test_a_cover_with_a_credit_names_it(family: str) -> None:
    cover = SlideCover(
        asset_id=family_project(family).id,
        staged_path="assets/covers/a.jpg",
        kind="photo",
        credit="Foto: Ana",
    )
    first = _slides(_drawn(family, slide_cover=cover))[0]
    assert '<div class="cover-card-credit">Foto: Ana</div>' in first
    other = {"backdrop": {"source": "picture", "picture": CHOSEN_NAME}}
    deck = family_deck(DeckCase(look=other))
    assert "Foto: Ana" not in _slides(_drawn(family, deck, slide_cover=cover))[0]
