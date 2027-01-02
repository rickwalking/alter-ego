"""The photo a company chose for the cover: where it goes, and what is not made.

Gherkin: tests/features/company_cover_choice_ae0815.feature
"""

from __future__ import annotations

import os
import time
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from rag_backend.application.services.carousel.chosen_cover import (
    cover_updates,
    put_cover_on,
)
from rag_backend.application.services.carousel.final_review_pictures import (
    picture_points,
)
from rag_backend.application.services.carousel.nodes.images import (
    ImageGenerationConfig,
    run_images,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.image_provider_registry import (
    ImageProviderRegistry,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import PhotoCredit, chosen_file
from rag_backend.modules.business_profile import (
    CoverPhoto,
    company_chosen,
    stamp_chosen_profile,
)
from rag_backend.modules.business_profile.domain.errors import CoverNotAChoiceError
from rag_backend.modules.editorial.infrastructure.carousel_automation import (
    hero_image_total,
)
from rag_backend.modules.slide_editor.public import CoverShelf, NewPicture
from tests.support.company_deck import company_slides
from tests.support.pictured_company import WITH_OBJECT, put_scenes
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

PICTURE = "a" * 32 + ".webp"
OTHER = "b" * 32 + ".webp"
CREDIT = PhotoCredit(
    author="Ana Reis",
    licence="CC BY 4.0",
    page="https://commons.wikimedia.org/wiki/File:Ada.jpg",
)
COVER = CoverPhoto(picture=PICTURE, credit=CREDIT)
WORN = {"backdrop": {"picture": PICTURE, "credit": CREDIT.model_dump()}}
Record = dict[str, object]


@pytest.fixture(autouse=True)
def _served(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _project(cover: CoverPhoto | None = COVER, **fields: object) -> CarouselProject:
    project = new_project(TEST_COMPANY, **fields)
    with company_chosen(TEST_COMPANY):
        stamp_chosen_profile(project, "generated", cover)
    return project


def _written(**look: object) -> Record:
    """Two slides as the step that writes the texts leaves them."""
    slides = [{"slide_index": 1, **look}, {"slide_index": 2}]
    return {
        "localized_slides": slides,
        "slide_drafts": [dict(each) for each in slides],
        "persona_scores": {},
    }


def _backdrops(updates: Record, key: str = "localized_slides") -> list[object]:
    slides = updates[key]
    assert isinstance(slides, list)
    return [each.get("look", {}).get("backdrop", {}).get("picture") for each in slides]


# Scenario: A company without a choice
def test_nothing_is_stored_without_a_choice() -> None:
    usual, project = new_project(TEST_COMPANY), new_project(TEST_COMPANY)
    with company_chosen(TEST_COMPANY):
        stamp_chosen_profile(project, None, None)
    assert project.business_profile_snapshot == usual.business_profile_snapshot
    assert cover_updates(project, {}, _written()) == {}


# Scenario: The personal studio has no such choice
def test_the_personal_studio_has_no_choice() -> None:
    with pytest.raises(CoverNotAChoiceError):
        stamp_chosen_profile(new_project(None), None, COVER)


# Scenario: The first slide shows the photo
def test_the_first_slide_gets_the_photo() -> None:
    updates = cover_updates(_project(), {}, _written())
    assert updates.keys() == {"localized_slides", "slide_drafts"}
    for key in updates:
        assert _backdrops(updates, key) == [PICTURE, None]
    (first, _) = updates["localized_slides"]
    assert first["look"]["backdrop"]["credit"] == CREDIT.model_dump()
    assert cover_updates(_project(), {}, {}) == {}


# Scenario: The texts are written again
def test_the_photo_stays_when_the_texts_are_written_again() -> None:
    before = _written(look=WORN)
    assert _backdrops(cover_updates(_project(), before, _written())) == [PICTURE, None]


# Scenario: The person changes the cover in the editor
def test_the_choice_of_the_person_stays() -> None:
    project = _project()
    assert cover_updates(project, _written(), _written()) == {}
    flat = {"backdrop": {"source": "flat", "picture": PICTURE}}
    assert cover_updates(project, _written(look=flat), _written()) == {}
    other = {"backdrop": {"picture": OTHER, "zoom": 150}}
    again = cover_updates(project, _written(look=other), _written())
    assert _backdrops(again) == [OTHER, None]
    kept = cover_updates(project, _written(look=WORN), _written(look=other))
    assert _backdrops(kept) == [OTHER, None]


# Scenario: A company without a choice
async def test_without_a_stored_carousel_nothing_happens(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    updates = _written()
    await put_cover_on(None, {"project_id": "x"}, updates)
    await put_cover_on(AsyncMock(), {}, updates)
    found = AsyncMock(return_value=None)
    monkeypatch.setattr(
        "rag_backend.application.services.carousel.chosen_cover.load_carousel_project",
        found,
    )
    await put_cover_on(AsyncMock(), {"project_id": "x"}, updates)
    found.assert_awaited_once()
    assert updates == _written()


async def _made(folder: Path, look: Record | None, cover: CoverPhoto | None) -> int:
    """How many pictures are counted; those made are in ``folder``."""
    project = _project(cover, output_dir=str(folder))

    def _dressed(slide: SlideData) -> SlideData:
        worn = look if slide.slide_number == 1 else None
        return replace(slide, image_prompt="A scene", look=worn)

    async def _draw(prompt: str, output_path: str, size: str | None = None) -> str:
        del prompt, size
        put_scenes(folder, int(Path(output_path).stem.rpartition("_")[2].split(".")[0]))
        return output_path

    service, repo = AsyncMock(), AsyncMock()
    service.generate_image = AsyncMock(side_effect=_draw)
    repo.get_slides_by_project = AsyncMock(return_value=[])
    await run_images(
        ImageGenerationConfig(
            project=project,
            slides=[_dressed(each) for each in company_slides()],
            output_dir=folder,
            repo=repo,
            image_registry=ImageProviderRegistry(
                gemini_service=service, openai_service=service
            ),
            progress_port=AsyncMock(),
        )
    )
    rows = [
        replace(
            row,
            image_prompt="A scene",
            extras={**(row.extras or {}), "look": look}
            if row.slide_number == 1 and look
            else row.extras,
        )
        for row in slide_rows(project)
    ]
    assert service.generate_image.await_count == hero_image_total(rows, project)
    return service.generate_image.await_count


# Scenario: No picture is made for the cover
async def test_no_picture_is_made_for_the_cover(tmp_path: Path) -> None:
    assert await _made(tmp_path, WORN, COVER) == len(WITH_OBJECT) - 1
    assert not (tmp_path / "images/slide_1.jpg").exists()
    assert (tmp_path / "images/slide_3.jpg").is_file()
    assert await _made(tmp_path, None, COVER) >= 1
    assert (tmp_path / "images/slide_1.jpg").is_file()


# Scenario: No picture is made for the cover
async def test_a_photo_of_the_editor_changes_nothing_elsewhere(tmp_path: Path) -> None:
    assert await _made(tmp_path, WORN, None) == len(WITH_OBJECT)


# Scenario: The final review
def test_the_final_review_looks_for_the_photo(tmp_path: Path) -> None:
    project = _project(output_dir=str(tmp_path))
    put_scenes(tmp_path, *WITH_OBJECT[1:])
    photo = tmp_path / chosen_file(PICTURE)
    photo.parent.mkdir(parents=True)
    photo.write_bytes((tmp_path / "images/slide_3.jpg").read_bytes())
    records = [
        {
            "slide_index": n,
            "slide_type": "content",
            **({"look": WORN} if n == 1 else {}),
        }
        for n in WITH_OBJECT
    ]
    assert picture_points(project, records) == []
    photo.unlink()
    assert [each.slide_index for each in picture_points(project, records)] == [1]


# Scenario: The photo of another company
def test_each_company_has_a_shelf_of_its_own(tmp_path: Path) -> None:
    mine, other = (CoverShelf.of_company(tmp_path, each) for each in ("a", "../a"))
    file = mine.keep(NewPicture(b"photo", ".webp", CREDIT))
    assert other.find(file.name) is None
    assert other.root.parent == mine.root.parent
    assert mine.find(file.name) == NewPicture(b"photo", ".webp", CREDIT)


# Scenario: A photo that is no longer kept
def test_what_nobody_used_goes_after_a_day(tmp_path: Path) -> None:
    shelf = CoverShelf.of_company(tmp_path, "a")
    old = shelf.keep(NewPicture(b"old", ".webp", CREDIT))
    plain = shelf.keep(NewPicture(b"plain", ".webp"))
    recent = shelf.keep(NewPicture(b"recent", ".jpg", CREDIT))
    yesterday = time.time() - 25 * 60 * 60
    for file in (old, plain):
        os.utime(file, (yesterday, yesterday))
    again = shelf.keep(NewPicture(b"plain", ".webp"))
    assert again == plain
    assert shelf.find(old.name) is None
    left = {each.name for each in old.parent.iterdir()}
    assert left == {plain.name, recent.name, recent.with_suffix(".json").name}
