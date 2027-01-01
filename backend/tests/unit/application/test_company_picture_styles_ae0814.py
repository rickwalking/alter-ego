"""Generated pictures on the slides of a company: who gets one, and how it is drawn.

Gherkin: tests/features/company_picture_styles_ae0814.feature
"""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from rag_backend.application.services.carousel.company_theme import (
    freeze_company_theme,
)
from rag_backend.application.services.carousel.final_review_pictures import (
    picture_points,
)
from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
    takes_full_pictures,
    would_show_picture,
)
from rag_backend.application.services.carousel.nodes.images import (
    ImageGenerationConfig,
    run_images,
)
from rag_backend.application.services.carousel.theme_resolver import resolve_theme
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template.etiqueta import drawn_labels
from rag_backend.application.services.carousel_template.theme_mode import (
    relative_luminance,
)
from rag_backend.application.services.image_provider_registry import (
    ImageProviderRegistry,
)
from rag_backend.domain.constants.carousel import VALID_IMAGE_STYLES
from rag_backend.domain.constants.visual_templates import (
    SCENE_TEMPLATES,
    PictureChoice,
)
from rag_backend.modules.business_profile import carousel_profile
from rag_backend.modules.business_profile.domain.errors import (
    DesignTakesNoPicturesError,
    PicturesNotAChoiceError,
)
from rag_backend.modules.editorial.infrastructure.carousel_automation import (
    hero_image_total,
)
from tests.support.company_deck import company_slides
from tests.support.company_families import (
    PALETTES,
    company_profile,
    company_project,
)
from tests.support.etiqueta_deck import page_for
from tests.support.pictured_company import WITH_OBJECT, pictured_project, put_scenes
from tests.support.served_companies import serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

PHOTO_FAMILIES = ("cartaz_de_feira", "parede_de_numeros", "legenda_de_filme")
CHOSEN = "a" * 32 + ".jpg"
_DARK = {"comic_neon", "cinematic", "hyperreal", "neo_anime"}
_SECTION = re.compile(r'<section [^>]*data-etiqueta-slide="(\d+)".*?</section>', re.S)


@pytest.fixture(autouse=True)
def _served(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _drawn(folder: Path, slides: list[SlideData] | None = None) -> dict[int, str]:
    """The slides of a carousel with generated pictures under ``folder``."""
    project = pictured_project(output_dir=str(folder))
    page = page_for(project, slides or company_slides(), "pt")
    return {int(found[1]): found[0] for found in _SECTION.finditer(page)}


def _with_look(number: int, **backdrop: object) -> list[SlideData]:
    return [
        replace(each, look={"backdrop": backdrop})
        if each.slide_number == number
        else each
        for each in company_slides()
    ]


# Scenario: A company without a choice
# Scenario: The drawings are chosen by name
@pytest.mark.parametrize("choice", [None, "drawn"])
def test_without_the_choice_nothing_changes(
    choice: PictureChoice | None, tmp_path: Path
) -> None:
    usual = new_project("seguros-teste")
    project = pictured_project(choice, output_dir=str(tmp_path))
    put_scenes(tmp_path, *WITH_OBJECT)

    assert project.business_profile_snapshot == usual.business_profile_snapshot
    assert "pictures" not in str(project.business_profile_snapshot)
    assert artwork_slide_numbers(project) == frozenset()
    project.id = usual.id
    page = page_for(project, company_slides(), "pt")
    assert page == page_for(usual, company_slides(), "pt")
    assert "data-picture" not in page
    freeze_company_theme(project)
    assert project.theme_snapshot is None


# Scenario: A company asks for pictures in a style
def test_the_choice_is_kept_with_the_carousel() -> None:
    project = pictured_project()
    assert carousel_profile(project).visual.pictures == "generated"
    assert not takes_full_pictures(project)


# Scenario: The personal studio has no such choice
@pytest.mark.parametrize("choice", ["drawn", "generated"])
def test_the_personal_studio_has_no_choice(choice: PictureChoice) -> None:
    with pytest.raises(PicturesNotAChoiceError):
        pictured_project(choice, company=None)


# Scenario: A design that draws every slide itself
@pytest.mark.parametrize("family", sorted(SCENE_TEMPLATES))
def test_a_design_of_scenes_takes_none(family: str) -> None:
    with pytest.raises(DesignTakesNoPicturesError):
        pictured_project(visual_template=family)
    drawn = pictured_project("drawn", visual_template=family)
    assert carousel_profile(drawn).visual.pictures is None


async def _made(project_folder: Path, **fields: object) -> list[int]:
    """The slides a picture is made for."""
    project = pictured_project(output_dir=str(project_folder), **fields)
    slides = [replace(each, image_prompt="A scene") for each in company_slides()]
    drawn: list[int] = []

    async def _draw(prompt: str, output_path: str, size: str | None = None) -> str:
        del prompt
        assert size is None
        drawn.append(int(Path(output_path).stem.rpartition("_")[2].split(".")[0]))
        put_scenes(project_folder, drawn[-1])
        return output_path

    service, repo = AsyncMock(), AsyncMock()
    service.generate_image = AsyncMock(side_effect=_draw)
    repo.get_slides_by_project = AsyncMock(return_value=[])
    registry = ImageProviderRegistry(gemini_service=service, openai_service=service)
    await run_images(
        ImageGenerationConfig(
            project=project,
            slides=slides,
            output_dir=project_folder,
            repo=repo,
            image_registry=registry,
            progress_port=AsyncMock(),
        )
    )
    rows = [replace(each, image_prompt="A scene") for each in slide_rows(project)]
    assert hero_image_total(rows, project) == len(drawn)
    return sorted(drawn)


# Scenario: Only slides that can show a picture get one
async def test_only_slides_with_an_object_get_a_picture(tmp_path: Path) -> None:
    assert await _made(tmp_path) == list(WITH_OBJECT)
    slides = {each.slide_number: each for each in company_slides()}
    project = pictured_project()
    shown = [number for number in slides if would_show_picture(project, slides[number])]
    assert shown == list(WITH_OBJECT)


# Scenario: The designs with a place for pictures
@pytest.mark.parametrize("family", PHOTO_FAMILIES)
async def test_the_picture_designs_get_all_of_theirs(
    tmp_path: Path, family: str
) -> None:
    assert await _made(tmp_path, visual_template=family) == list(range(1, 8))
    project = pictured_project(output_dir=str(tmp_path), visual_template=family)
    page = page_for(project, company_slides(), "pt")
    assert "images/slide_3.jpg" in page
    assert would_show_picture(project, company_slides()[1])


# Scenario: The picture takes the place of the drawing
def test_the_picture_is_printed(tmp_path: Path) -> None:
    put_scenes(tmp_path, *WITH_OBJECT, 2, 8)
    slides = _drawn(tmp_path)
    for number, slide in slides.items():
        shown = f'src="images/slide_{number}.jpg"' in slide
        assert shown == (number in WITH_OBJECT)
        assert ('data-picture="shown"' in slide) == (number in WITH_OBJECT)
    assert "apólice</text>" not in slides[3]
    project = pictured_project(output_dir=str(tmp_path))
    records = [
        {"number": each.slide_number, "type": each.slide_type, "visual": each.visual}
        for each in company_slides()
    ]
    assert drawn_labels(project, records, "pt")[3] == ()

    styled = _drawn(tmp_path, _with_look(3, brightness=60))
    assert "brightness(60%)" in styled[3]
    assert "brightness" not in styled[4]


# Scenario: A picture that is missing
def test_a_missing_picture_leaves_the_drawing(tmp_path: Path) -> None:
    put_scenes(tmp_path, 1, 4, 5, 6)
    slide = _drawn(tmp_path)[3]
    assert 'data-picture="missing"' in slide
    assert "<img" not in slide
    assert "<g data-art" in slide


def _reported(folder: Path, slides: list[SlideData]) -> list[int | None]:
    project = pictured_project(output_dir=str(folder))
    records = [
        {
            "slide_index": each.slide_number,
            "slide_type": each.slide_type,
            "presentation_pt": {"summary_points": each.summary_points},
            "look": each.look,
        }
        for each in slides
    ]
    return [point.slide_index for point in picture_points(project, records)]


# Scenario: A picture that is missing
# Scenario: A slide that could not show a picture
# Scenario: Back to the drawing
def test_the_review_names_only_what_can_be_shown(tmp_path: Path) -> None:
    put_scenes(tmp_path, 1, 4, 5, 6)
    assert _reported(tmp_path, company_slides()) == [3]
    assert _reported(tmp_path, _with_look(3, source="flat")) == []


# Scenario: A picture chosen in the editor
def test_a_chosen_picture_wins(tmp_path: Path) -> None:
    put_scenes(tmp_path, *WITH_OBJECT)
    slide = _drawn(tmp_path, _with_look(3, picture=CHOSEN))[3]
    assert f"images/chosen/{CHOSEN}" in slide
    assert "slide_3.jpg" not in slide


# Scenario: Back to the drawing
@pytest.mark.parametrize("made", [True, False])
def test_the_drawing_comes_back(tmp_path: Path, *, made: bool) -> None:
    put_scenes(tmp_path, *(WITH_OBJECT if made else (1, 4, 5, 6)))
    slide = _drawn(tmp_path, _with_look(3, source="flat"))[3]
    assert 'data-picture="drawn"' in slide
    assert "<img" not in slide
    assert "<g data-art" in slide


# Scenario: Colours for light and dark styles
@pytest.mark.parametrize("colors", PALETTES)
@pytest.mark.parametrize("style", sorted(VALID_IMAGE_STYLES))
def test_the_pictures_get_the_colours_of_the_company(colors: str, style: str) -> None:
    profile = company_profile(colors)
    visual = profile.visual.model_copy(update={"pictures": "generated"})
    project = company_project(
        None, profile.model_copy(update={"visual": visual}), image_style=style
    )
    freeze_company_theme(project)
    theme = resolve_theme(project)
    assert project.theme_snapshot is not None
    assert theme["background"] == project.theme_snapshot["background"]
    ground = relative_luminance(theme["background"])
    is_dark = style in _DARK
    assert project.theme_snapshot["mode"] == ("dark" if is_dark else "light")
    assert ground < 0.3 if is_dark else ground > 0.5
