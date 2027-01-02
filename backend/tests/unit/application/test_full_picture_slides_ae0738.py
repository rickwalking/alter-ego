"""New carousels: a picture on every slide, in the shape of the slide.

Gherkin: tests/features/full_picture_slides_ae0738.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
    takes_full_pictures,
)
from rag_backend.application.services.carousel.image_prompt_package import (
    ImagePromptPackageRequest,
    render_image_prompt_package,
)
from rag_backend.application.services.carousel.presentation_policy_range import (
    parse_look,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    PresentationPolicyError,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
    project_policy,
)
from rag_backend.application.services.carousel.types import SlideData, SlideDict
from rag_backend.application.services.carousel_template.hook_title import (
    HOOK_TEXT_ROOM,
    hook_title_size,
)
from rag_backend.application.services.carousel_template.html_template import (
    build_carousel_html,
)
from rag_backend.application.services.carousel_template.readable_color import (
    READABLE,
    READABLE_LARGE,
    ShadedPicture,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.application.services.image_style_strategies import (
    IMAGE_STRATEGY_REGISTRY,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.external.gemini_image import _shape
from rag_backend.modules.business_profile import company_chosen, stamp_chosen_profile
from tests.support.served_companies import TEST_COMPANY, serve_companies

THEME = {"primary": "#8b5cf6", "accent": "#f59e0b", "background": "#0a0e17"}
WIDE_WORDS = ("wide", "panoramic", "anamorphic", "2.39", "3:1", "negative space")
EARLIER = {
    "news_analysis": "hero_lower_third_v4",
    "pov": "pov_hook_v1",
    "educational": "educational_v1",
}
DECKS = [
    ("news_analysis", 7),
    ("news_analysis", 8),
    ("pov", 8),
    ("pov", 9),
    ("pov", 10),
    ("pov_news", 9),
    ("educational", 7),
    ("educational", 8),
]


def _project(mode: str, count: int, version: str | None = None) -> CarouselProject:
    project = CarouselProject(
        topic="Agentes de IA em paralelo",
        audience="Pessoas que programam",
        niche="Agentes de IA",
        slide_count=count,
        presentation_policy_version=version or create_time_policy_version(mode),
    )
    project.content_mode = mode
    project.hook_asset_id = uuid4()
    project.hook_asset_staged_path = "assets/creators/owner.webp"
    return project


def _deck(project: CarouselProject) -> list[SlideDict]:
    return [
        SlideDict(
            number=str(slide.slide_number),
            type=slide.slide_type,
            heading=f"Slide {slide.slide_number}",
            body="Um texto.",
        )
        for slide in project_policy(project).slides
    ]


def _page(project: CarouselProject) -> str:
    return build_carousel_html(
        project, _deck(project), THEME, strategy_registry=bootstrap_strategies()
    )


def _prompt(project: CarouselProject):
    slide = SlideData(2, "content", "Título", "Texto", image_prompt="A calm desk")
    return render_image_prompt_package(
        ImagePromptPackageRequest(project=project, slide=slide, theme=THEME)
    )


# Scenario: Every slide but the closing card gets its own picture
# Scenario: The first slide of a point of view keeps the owner's photo
@pytest.mark.parametrize(("mode", "count"), DECKS)
def test_every_slide_but_the_last_has_its_own_picture(mode: str, count: int) -> None:
    project = _project(mode, count)
    own_photo = {1} if mode.startswith("pov") else set()
    assert artwork_slide_numbers(project) == set(range(1, count)) - own_photo
    page = _page(project)
    for number in range(1, count):
        shown = page.count(f'src="images/slide_{number}.jpg"')
        assert shown == (0 if number in own_photo else 1)
    assert f"images/slide_{count}.jpg" not in page
    assert page.count("assets/creators/owner.webp") == len(own_photo)


# Scenario: A picture is asked for in the shape of the slide
@pytest.mark.parametrize(("model", "style"), sorted(IMAGE_STRATEGY_REGISTRY))
def test_a_picture_is_tall_and_fills_its_slide(model: str, style: str) -> None:
    project = _project("news_analysis", 7)
    project.image_model, project.image_style = model, style
    prompt = _prompt(project)
    assert prompt.size == "1024x1536"
    assert "no black bars" in prompt.rendered_prompt
    assert prompt.rendered_prompt.endswith("Scene: A calm desk")
    assert not [word for word in WIDE_WORDS if word in prompt.rendered_prompt.lower()]


# Scenario: A carousel made before asks for the same pictures
@pytest.mark.parametrize(("model", "style"), sorted(IMAGE_STRATEGY_REGISTRY))
def test_an_earlier_carousel_asks_for_the_same_picture(model: str, style: str) -> None:
    project = _project("news_analysis", 7, EARLIER["news_analysis"])
    project.image_model, project.image_style = model, style
    prompt = _prompt(project)
    assert prompt.size is None
    assert prompt.rendered_prompt == IMAGE_STRATEGY_REGISTRY[model, style].wrap(
        "A calm desk", THEME
    )


def test_a_model_that_takes_proportions_gets_them() -> None:
    assert _shape(None) is None
    shape = _shape("1024x1536")
    assert shape is not None
    assert shape.aspect_ratio == "2:3"


# Scenario: The subject above the title is short or absent
@pytest.mark.parametrize(
    ("subject", "shown"),
    [
        ("Agentes de IA", True),
        ("x" * 30, True),
        ("x" * 31, False),
        ("agentes de ia  em paralelo", False),
        ("  ", False),
    ],
)
def test_only_a_short_subject_is_written(subject: str, shown: bool) -> None:
    project = replace(_project("news_analysis", 7), niche=subject)
    page = _page(project)
    assert ('class="s1-badge"' in page) is shown
    assert project.audience not in page


# Scenario: A carousel made before is drawn as before
@pytest.mark.parametrize("mode", EARLIER)
def test_an_earlier_carousel_keeps_its_look(mode: str) -> None:
    project = _project(mode, 8, EARLIER[mode])
    assert not takes_full_pictures(project)
    page = _page(project)
    assert "full-picture" not in page
    assert '<html class="dark"' in page


# Scenario: A template that draws its own objects takes no picture
def test_a_drawn_template_takes_no_picture(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)
    project = _project("educational", 8)
    with company_chosen(TEST_COMPANY):
        stamp_chosen_profile(project)
    assert artwork_slide_numbers(project) == frozenset()
    assert not takes_full_pictures(project)
    assert "images/slide_" not in _page(project)


def test_a_contract_names_a_known_look() -> None:
    assert parse_look({}) == "classic"
    with pytest.raises(PresentationPolicyError):
        parse_look({"look": "neon"})


def test_a_missing_contract_has_no_look() -> None:
    assert not takes_full_pictures(_project("news_analysis", 7, "unknown_v9"))


def test_the_contracts_differ_only_in_pictures_look_and_cover_text() -> None:
    folder = Path("src/rag_backend/agents/skills/carousel-pipeline/contracts")
    later = {"news_analysis": 7, "pov": 9, "educational": 8}
    for mode, earlier in EARLIER.items():
        new = project_policy(_project(mode, later[mode]))
        old = project_policy(_project(mode, later[mode], earlier))
        assert (folder / f"{new.version}.yaml").is_file()
        cover = {"intro_subtitle": new.copy_budgets["intro_subtitle"]}
        assert new.copy_budgets == {**old.copy_budgets, **cover}
        assert new.rule_severities == old.rule_severities
        assert [slide.role for slide in new.slides] == [s.role for s in old.slides]


# Scenario: The title of a cover stays above the person
@pytest.mark.parametrize(
    ("title", "size"),
    [
        ("Erro.", 92),
        ("IA embarcada não vem de modelo maior.", 76),
        ("'Nvidia é só hardware.' Mentira. Virou modelo de fronteira.", 60),
        ("palavra " * 40, 52),
    ],
)
def test_a_longer_title_has_smaller_letters(title: str, size: int) -> None:
    assert hook_title_size(title) == size
    assert size <= HOOK_TEXT_ROOM


def test_only_the_new_look_sizes_the_title() -> None:
    assert '"--hook-size: 92"' in _page(_project("pov", 9))
    assert "--hook-size:" not in _page(_project("pov", 9, EARLIER["pov"]))


# Scenario: The colours of the deck stay
def test_a_readable_colour_does_not_change() -> None:
    dark = ShadedPicture("#0f0a17", 0.84, "#ffffff")
    assert dark.readable("#f97316", READABLE_LARGE) == "#f97316"
    assert dark.readable("#a855f7", 3) == "#a855f7"


def test_a_weak_colour_moves_only_as_far_as_reading_needs() -> None:
    dark = ShadedPicture("#0f0a17", 0.84, "#ffffff")
    lighter = dark.readable("#a855f7", READABLE)
    assert lighter not in {"#a855f7", "#ffffff"}
    red, green, blue = bytes.fromhex(lighter[1:])
    assert blue > red > green
    light = ShadedPicture("#f8f6f0", 0.84, "#16181d")
    assert light.readable("#facc15", READABLE) not in {"#facc15", "#16181d"}


def test_a_colour_that_never_passes_becomes_the_text_colour() -> None:
    assert ShadedPicture("#777777", 0.84, "#ffffff").readable("#777777", 9) == "#ffffff"
