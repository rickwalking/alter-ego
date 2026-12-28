"""A realistic photograph as a picture style.

Gherkin: tests/features/photo_style_ae0757.feature
"""

from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

import pytest

from rag_backend.application.services.carousel.image_prompt_package import (
    ImagePromptPackageRequest,
    render_image_prompt_package,
)
from rag_backend.application.services.carousel.title_scene import title_scene
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.domain.constants import VALID_IMAGE_STYLES
from rag_backend.domain.constants.image_style_prompts import STYLE_NAMES
from rag_backend.domain.models import CarouselProject

pytestmark = pytest.mark.unit

_PHOTO = "photo_editorial"
_TITLE = "Contratos & prazos mudam o custo"
_DARK = {"background": "#0a0e17", "accent": "#2dd4a7", "primary": "#7c5cff"}
_LIGHT = {"background": "#f6f1e6", "accent": "#c8452b", "primary": "#222222"}
_LOCALE = "frontend/src/i18n/locales/pt.json"
_SLIDES = range(2, 10)
_CAROUSEL = UUID(int=8)


def _prompt(
    scene: str,
    *,
    style: str = _PHOTO,
    number: int = 2,
    theme: dict[str, str] = _DARK,
    carousel: UUID = _CAROUSEL,
) -> str:
    project = CarouselProject(
        id=carousel,
        topic="t",
        audience="a",
        niche="n",
        image_model="openai",
        image_style=style,
    )
    slide = SlideData(number, "", "", "", image_prompt=scene)
    package = render_image_prompt_package(
        ImagePromptPackageRequest(project, slide, theme)
    )
    return package.rendered_prompt


# Scenario: The look of a photograph
@pytest.mark.parametrize(("theme", "ground"), [(_DARK, "dark"), (_LIGHT, "light")])
def test_a_photograph_in_the_colors_of_the_palette(
    theme: dict[str, str], ground: str
) -> None:
    prompt = _prompt("A quiet workshop", theme=theme)
    assert prompt.startswith("Realistic editorial photograph")
    assert f"{ground} background near {theme['background']}" in prompt
    assert f"accent of {theme['accent']}" in prompt
    for never in ("no readable text", "no logos", "no likeness of any real person"):
        assert never in prompt


def test_a_palette_without_colors_still_gives_a_photograph() -> None:
    prompt = _prompt("A quiet workshop", theme={"primary": ""})
    assert "on a dark background." in prompt


# Scenario: Every slide shows something else
def test_no_two_neighbours_are_the_same_kind_of_picture() -> None:
    prompts = [_prompt(title_scene(_TITLE), number=number) for number in _SLIDES]
    assert len(set(prompts)) == len(prompts)
    for prompt in prompts:
        assert f'"{_TITLE}"' in prompt
        assert "Editorial illustration" not in prompt


# Scenario: Two carousels do not look alike
def test_the_same_slide_of_another_carousel_is_another_kind_of_picture() -> None:
    scene = title_scene(_TITLE)
    first, again = _prompt(scene), _prompt(scene)
    other = _prompt(scene, carousel=UUID(int=_CAROUSEL.int + 1))
    assert first == again
    assert first != other


# Scenario: A described picture stays as described
def test_a_described_scene_is_used_word_for_word() -> None:
    assert "Scene: Two bakers at dawn" in _prompt("Two bakers at dawn")
    assert "This picture:" not in _prompt("Two bakers at dawn")


# Scenario: The other styles do not change
@pytest.mark.parametrize("style", sorted(VALID_IMAGE_STYLES - {_PHOTO}))
def test_older_styles_keep_their_scene(style: str) -> None:
    prompt = _prompt(title_scene(_TITLE), style=style)
    assert f"Scene: Editorial illustration for carousel slide: {_TITLE}" in prompt


# Scenario: The one who draws knows the styles
def test_every_style_has_the_name_of_the_page() -> None:
    above = Path(__file__).parents
    page = next(each / _LOCALE for each in above if (each / _LOCALE).is_file())
    texts = json.loads(page.read_text(encoding="utf-8"))["slideEditor"]
    names = texts["askPicture"]["styles"]
    assert set(STYLE_NAMES) == VALID_IMAGE_STYLES
    assert names == STYLE_NAMES
