"""Give one slide another picture over HTTP, from every place it can come from.

Gherkin: tests/features/slide_pictures_ae0752.feature
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from io import BytesIO
from pathlib import Path
from typing import cast

import pytest
from httpx import Response
from PIL import Image

from rag_backend.api.routes.carousels import slide_editor_library
from rag_backend.infrastructure.config.settings import get_settings
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    Json,
    Page,
    Studio,
    companies,
    studio,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

RED, BLUE, GREEN = (220, 20, 20), (20, 20, 220), (20, 200, 20)
OWN_PICTURE = re.compile(r"/files/images/slide_(\d+)\.jpg")


@pytest.fixture(autouse=True)
def _own_library(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    monkeypatch.setenv("CAROUSEL_CREATOR_ASSETS_DIR", str(tmp_path / "library"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _picture(color: tuple[int, int, int], kind: str = "JPEG", **more: object) -> bytes:
    written = BytesIO()
    Image.new("RGB", (80, 100), color).save(written, kind, **more)
    return written.getvalue()


def _paint(studio: Studio, name: str, color: tuple[int, int, int]) -> Path:
    file = studio.folder / "images" / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(_picture(color))
    return file


async def _other_folder(studio: Studio, name: str) -> None:
    studio.folder = studio.folder.parent / name
    studio.folder.mkdir()


async def _find(page: Page, source: str, offset: int = 0) -> Json:
    answer = await page.client.get(
        f"{page.url}/picture-choices",
        params={"source": source, "offset": offset},
        headers=page.headers,
    )
    assert answer.status_code == 200, answer.text
    return cast(Json, answer.json())


def _names(found: Json) -> list[str]:
    groups = cast(list[Json], found["groups"])
    return [
        str(each["name"])
        for group in groups
        for each in cast(list[Json], group["pictures"])
    ]


def _carousels(found: Json) -> list[str]:
    groups = cast(list[Json], found["groups"])
    return [
        str(cast(list[Json], group["pictures"])[0]["carousel_id"]) for group in groups
    ]


async def _choose(page: Page, carousel_id: str | None, name: str) -> Response:
    return await page.client.post(
        f"{page.url}/picture-choices",
        json={"carousel_id": carousel_id, "name": name},
        headers=page.headers,
    )


async def _send(page: Page, content: bytes, kind: str = "image/png") -> Response:
    return await page.client.post(
        f"{page.url}/picture-choices/upload",
        files={"file": ("me.png", content, kind)},
        headers=page.headers,
    )


def _with(picture: str | None, **more: object) -> Json:
    look = {"backdrop": {"picture": picture, **more}} if picture else {}
    return {"index": 3, "look": look}


async def _drawn(page: Page, language: str = "pt") -> str:
    answer = await page.client.get(
        f"{page.url}/drawing/{language}", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return cast(str, answer.json()["page"])


# Scenario: A replaced picture is chosen again
# Scenario: The original picture comes back
@pytest.mark.parametrize("finished", [False, True])
async def test_only_one_slide_gets_the_earlier_picture(
    studio: Studio, *, finished: bool
) -> None:
    page = await studio.page(None, finished=finished)
    for number in range(1, 11):
        _paint(studio, f"slide_{number}.jpg", (number, 0, 0))
    earlier = _paint(studio, "earlier/slide_3-17.jpg", RED)
    before = OWN_PICTURE.findall(await _drawn(page))
    assert "3" in before
    found = await _find(page, "this_carousel")
    assert "earlier/slide_3-17.jpg" in _names(found)

    kept = await _choose(page, page.project_id, "earlier/slide_3-17.jpg")
    picture = kept.json()["picture"]
    assert (await page.put(_with(picture))).status_code == 200

    for language in ("pt", "en"):
        drawn = await _drawn(page, language)
        assert f"/files/images/chosen/{picture}" in drawn
        assert OWN_PICTURE.findall(drawn) == [one for one in before if one != "3"]
    served = await page.client.get(
        f"{page.url}/files/images/chosen/{picture}", headers=page.headers
    )
    assert served.content == earlier.read_bytes()
    again = _names(await _find(page, "this_carousel"))
    assert f"chosen/{picture}" in again
    assert "earlier/slide_3-17.jpg" not in again

    await page.put(_with(None))
    assert page.seen["changed"] is False
    assert OWN_PICTURE.findall(await _drawn(page)) == before


# Scenario: A colour is put over a chosen picture
async def test_a_chosen_picture_is_still_there_under_a_colour(studio: Studio) -> None:
    page = await studio.page(None)
    picture = (await _send(page, _picture(RED, "PNG"))).json()["picture"]
    assert (await page.put(_with(picture, source="gradient"))).status_code == 200
    assert picture not in await _drawn(page)
    look = cast(Json, page.slide(3)["look"])
    assert cast(Json, look["backdrop"])["picture"] == picture
    await page.put(_with(picture))
    assert picture in await _drawn(page)


# Scenario: A picture of another carousel
async def test_a_picture_of_another_carousel_is_copied(studio: Studio) -> None:
    source = await studio.page(TEST_COMPANY)
    blue = _paint(studio, "slide_2.jpg", BLUE)
    await _other_folder(studio, "second")
    page = await studio.page(TEST_COMPANY)

    found = await _find(page, "other_carousels")
    assert source.project_id in _carousels(found)
    assert page.project_id not in _carousels(found)
    small = cast(list[Json], cast(list[Json], found["groups"])[0]["pictures"])[0]
    assert str(small["small"]).startswith("data:image/webp;base64,")

    kept = await _choose(page, source.project_id, "slide_2.jpg")
    assert kept.status_code == 200, kept.text
    copy = studio.folder / "images" / "chosen" / kept.json()["picture"]
    assert copy.read_bytes() == blue.read_bytes()
    assert not list(studio.folder.glob("tmp*"))


# Scenario: A picture of another company
async def test_pictures_of_another_company_stay_there(studio: Studio) -> None:
    source = await studio.page(NEW_COMPANY)
    _paint(studio, "slide_2.jpg", BLUE)
    await _other_folder(studio, "second")
    page = await studio.page(TEST_COMPANY)
    assert source.project_id not in _carousels(await _find(page, "other_carousels"))
    refused = await _choose(page, source.project_id, "slide_2.jpg")
    assert refused.status_code == 404

    own = await studio.page(None)
    refused = await _choose(own, source.project_id, "slide_2.jpg")
    assert refused.status_code == 404


# Scenario: The person's own photos
async def test_own_photos_are_for_personal_carousels(studio: Studio) -> None:
    page = await studio.page(None)
    stored = await page.client.post(
        "/api/carousels/creator-assets",
        files={"file": ("me.png", _picture(GREEN, "PNG"), "image/png")},
        data={"role": "pov"},
        headers=page.headers,
    )
    assert stored.status_code == 201, stored.text
    photo = stored.json()["id"]
    assert photo in _names(await _find(page, "photos"))
    kept = await _choose(page, None, photo)
    assert str(kept.json()["picture"]).endswith(".webp")
    assert (await page.put(_with(kept.json()["picture"]))).status_code == 200

    company = await studio.page(TEST_COMPANY)
    company.headers = page.headers
    assert (await _find(company, "photos"))["groups"] == []
    assert (await _choose(company, None, photo)).status_code == 404


# Scenario: A picture is sent
async def test_a_sent_picture_is_written_anew(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    hidden = Image.Exif()
    hidden[0x010E] = "secret place"
    sent = await _send(page, _picture(RED, "PNG", exif=hidden))
    assert sent.status_code == 200, sent.text
    file = studio.folder / "images" / "chosen" / sent.json()["picture"]
    assert b"secret place" not in file.read_bytes()
    with Image.open(file) as image:
        assert image.format == "WEBP"

    refused = await _send(page, b"<svg></svg>")
    assert refused.status_code == 400
    assert refused.json()["detail"] == "creator_asset_magic_bytes_mismatch"
    assert (await _send(page, _picture(RED), "image/svg+xml")).status_code == 400


async def test_nothing_is_kept_before_the_first_pictures(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    refused = await _send(page, _picture(RED, "PNG"))
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "waiting_for_pictures"


# Scenario: A look that names a picture the carousel does not keep
async def test_a_look_cannot_name_a_missing_picture(studio: Studio) -> None:
    page = await studio.page(None)
    refused = await page.put(_with(f"{'a' * 32}.jpg"))
    assert refused.status_code == 422
    detail = refused.json()["detail"]
    assert (detail["code"], detail["slide_index"]) == ("picture_gone", 3)
    assert (await page.load())["changed"] is False
    assert (await page.put(_with("../slide_1.jpg"))).status_code == 422


# Scenario: Something else in the folder of the pictures
@pytest.mark.parametrize(
    "name", ["../../secret.txt", "avatar.png", "chosen/../slide_1.jpg", "slide_99.jpg"]
)
async def test_only_pictures_of_slides_can_be_chosen(studio: Studio, name: str) -> None:
    page = await studio.page(None)
    _paint(studio, "avatar.png", RED)
    assert "avatar.png" not in _names(await _find(page, "this_carousel"))
    assert (await _choose(page, page.project_id, name)).status_code == 404


# Scenario: Many carousels
async def test_more_carousels_come_without_repeating(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(slide_editor_library, "_CAROUSELS_AT_ONCE", 2)
    monkeypatch.setattr(slide_editor_library, "_ROWS_AT_ONCE", 3)
    made = set()
    for number in range(5):
        await _other_folder(studio, f"deck{number}")
        made.add((await studio.page(NEW_COMPANY)).project_id)
    await _other_folder(studio, "last")
    page = await studio.page(NEW_COMPANY)
    seen: list[str] = []
    offset: object = 0
    while offset is not None:
        found = await _find(page, "other_carousels", cast(int, offset))
        assert len(cast(list[Json], found["groups"])) <= 2
        seen += _carousels(found)
        offset = found["next_offset"]
    assert len(seen) == len(set(seen))
    assert made <= set(seen)
