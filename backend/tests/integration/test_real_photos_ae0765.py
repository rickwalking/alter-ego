"""Put a photo of others on a slide over HTTP, with its author.

Gherkin: tests/features/real_photos_ae0765.feature
"""

from __future__ import annotations

from io import BytesIO
from typing import cast

import pytest
from httpx import Response
from PIL import Image

from rag_backend.domain.models.slide_look import PhotoCredit
from rag_backend.modules.slide_editor import bootstrap
from rag_backend.modules.slide_editor.application.photo_shelf import (
    PhotoMemory,
    PhotoShelf,
)
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.constants import CODE_PHOTOS_UNREACHABLE
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo import (
    Photo,
    PhotoFile,
    PhotoSource,
)
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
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

TITLE = "File:Ada Lovelace.jpg"
CREDIT = PhotoCredit(
    author="Ana <Reis>",
    licence="CC BY 4.0",
    page="https://commons.wikimedia.org/wiki/File:Ada_Lovelace.jpg",
)


def _jpeg() -> bytes:
    written = BytesIO()
    Image.new("RGB", (80, 100), (9, 90, 9)).save(written, "JPEG")
    return written.getvalue()


class StillLibrary:
    """One photo that never changes."""

    def __init__(self) -> None:
        self.free, self.busy, self.file = True, False, _jpeg()

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        if self.busy:
            raise EditorRefusalError(CODE_PHOTOS_UNREACHABLE)
        photo = await self.photo(words.own, offset)
        return FoundPhotos([photo] if photo else [], offset + 24)

    async def photo(self, title: str, width: int) -> Photo | None:
        del title, width
        file = PhotoFile("https://upload.test/a.jpg", "image/jpeg", (800, 1000))
        return Photo(TITLE, CREDIT, _jpeg(), file, TITLE) if self.free else None

    async def content(self, photo: Photo) -> bytes | None:
        del photo
        return self.file


async def _as_typed(typed: str) -> PhotoWords:
    return PhotoWords(typed)


@pytest.fixture
def library(monkeypatch: pytest.MonkeyPatch) -> StillLibrary:
    still = StillLibrary()
    shelf = PhotoShelf({PhotoSource.COMMONS: still}, _as_typed, PhotoMemory())
    monkeypatch.setattr(bootstrap, "PhotoShelf", lambda *_: shelf)
    return still


async def _find(page: Page, **params: str | int) -> Response:
    return await page.client.get(
        f"{page.url}/photos", params=params, headers=page.headers
    )


async def _take(page: Page, *, rights_known: bool = True) -> Response:
    return await page.client.post(
        f"{page.url}/photos",
        json={"title": TITLE, "rights_known": rights_known},
        headers=page.headers,
    )


def _with(picture: str, **more: object) -> Json:
    return {"index": 3, "look": {"backdrop": {"picture": picture, **more}}}


def _credit_on(page: Page) -> object:
    look = cast(Json, page.slide(3)["look"])
    return cast(Json, look["backdrop"]).get("credit")


async def _drawn(page: Page, language: str = "pt") -> str:
    answer = await page.client.get(
        f"{page.url}/drawing/{language}", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return cast(str, answer.json()["page"])


# Scenario: A photo is found
@pytest.mark.parametrize("company", [None, TEST_COMPANY, NEW_COMPANY])
async def test_every_studio_finds_photos(
    studio: Studio, library: StillLibrary, company: str | None
) -> None:
    del library
    page = await studio.page(company)
    found = (await _find(page, name="Ada", after="commons:24")).json()
    [photo] = found["photos"]
    assert photo["small"].startswith("data:image/webp;base64,")
    assert (photo["source"], photo["title"], photo["name"]) == ("commons", TITLE, TITLE)
    assert photo["credit"] == CREDIT.model_dump()
    assert found["after"] == "commons:48"
    assert found["asks_for_rights"] is (company is not None)
    assert (await _find(page, name="A")).status_code == 422


# Scenario: The author is named on the slide
# Scenario: Another picture takes its place
@pytest.mark.parametrize("finished", [False, True])
async def test_the_slide_names_the_author(
    studio: Studio, library: StillLibrary, *, finished: bool
) -> None:
    del library
    page = await studio.page(None, finished=finished)
    (studio.folder / "images").mkdir(exist_ok=True)
    kept = (await _take(page, rights_known=False)).json()
    assert kept["credit"] == CREDIT.model_dump()
    assert (await page.put(_with(kept["picture"]))).status_code == 200
    drawn = await _drawn(page)
    assert "Foto: Ana &lt;Reis&gt; · CC BY 4.0 (editada)" in drawn
    assert drawn.count('class="look-credit"') == 1
    assert "Photo: Ana &lt;Reis&gt; · CC BY 4.0 (edited)" in await _drawn(page, "en")
    assert (studio.folder / "images" / "chosen" / kept["picture"]).is_file()

    await page.put(_with(kept["picture"], source="flat"))
    assert 'class="look-credit"' not in await _drawn(page)


# Scenario: A page sends another credit
@pytest.mark.parametrize("author", [None, "Somebody"])
async def test_the_kept_author_stands(
    studio: Studio, library: StillLibrary, author: str | None
) -> None:
    del library
    page = await studio.page(None)
    picture = (await _take(page)).json()["picture"]
    sent = {**CREDIT.model_dump(), "author": author} if author else None
    assert (await page.put(_with(picture, credit=sent))).status_code == 200
    assert _credit_on(page) == CREDIT.model_dump()


async def test_no_author_is_made_up_for_an_own_picture(studio: Studio) -> None:
    page = await studio.page(None)
    sent = await page.client.post(
        f"{page.url}/picture-choices/upload",
        files={"file": ("me.jpg", _jpeg(), "image/jpeg")},
        headers=page.headers,
    )
    assert sent.json()["credit"] is None
    picture = sent.json()["picture"]
    await page.put(_with(picture, credit=CREDIT.model_dump()))
    assert _credit_on(page) is None


# Scenario: The photo is used in another carousel
async def test_the_author_goes_with_the_photo(
    studio: Studio, library: StillLibrary
) -> None:
    del library
    source = await studio.page(TEST_COMPANY)
    picture = (await _take(source)).json()["picture"]
    studio.folder = studio.folder.parent / "second"
    studio.folder.mkdir()
    page = await studio.page(TEST_COMPANY)
    copied = await page.client.post(
        f"{page.url}/picture-choices",
        json={"carousel_id": source.project_id, "name": f"chosen/{picture}"},
        headers=page.headers,
    )
    assert copied.json() == {"picture": picture, "credit": CREDIT.model_dump()}
    await page.put(_with(picture))
    assert _credit_on(page) == CREDIT.model_dump()


# Scenario: The rights of the person on the photo
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_a_company_says_that_it_knows(
    studio: Studio, library: StillLibrary, company: str
) -> None:
    del library
    page = await studio.page(company)
    refused = await _take(page, rights_known=False)
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "rights_not_confirmed"
    assert not (studio.folder / "images" / "chosen").exists()
    assert (await _take(page)).status_code == 200


# Scenario: The licence changed
async def test_nothing_is_kept_of_a_photo_no_longer_free(
    studio: Studio, library: StillLibrary
) -> None:
    page = await studio.page(None)
    library.free = False
    refused = await _take(page)
    assert refused.json()["detail"]["code"] == "photo_not_free"
    library.free, library.file = True, b"<svg/>"
    assert (await _take(page)).status_code == 400
    assert not (studio.folder / "images" / "chosen").exists()


# Scenario: Wikimedia Commons is busy
async def test_a_busy_library_is_told(studio: Studio, library: StillLibrary) -> None:
    page = await studio.page(None)
    library.busy = True
    refused = await _find(page, name="Ada")
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "photos_unreachable"
