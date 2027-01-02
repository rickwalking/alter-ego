"""Photos for a Portuguese word, whatever the language of the page.

Gherkin: tests/features/research_and_texts_ae0827.feature
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
import respx
from httpx import Request, Response

from rag_backend.api.routes.carousels.slide_editor_photos import PhotoWanted
from rag_backend.modules.slide_editor.application.photo_shelf import (
    PhotoMemory,
    PhotoSearch,
    PhotoShelf,
)
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.domain.photo import Photo, PhotoSource
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from rag_backend.modules.slide_editor.infrastructure.commons_photos import (
    COMMONS_API,
    CommonsPhotos,
)
from rag_backend.modules.slide_editor.infrastructure.english_words import (
    WIKIPEDIA,
    EnglishWords,
)

pytestmark = pytest.mark.unit

Json = dict[str, object]
_THUMB = "https://thumb.wikimedia.org/a.jpg"


class _Library:
    """Remembers the words it was asked for."""

    def __init__(self) -> None:
        self.words: list[PhotoWords] = []

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        del offset
        self.words.append(words)
        return FoundPhotos((), None)

    async def photo(self, title: str, width: int) -> Photo | None:
        raise NotImplementedError

    async def content(self, photo: Photo) -> bytes | None:
        raise NotImplementedError


@pytest.fixture
def web() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=False) as router:
        router.get(_THUMB).respond(200, content=b"small")
        yield router


def _article(title: str, english: str, *, namesakes: bool = False) -> Json:
    props: Json = {"pageprops": {"disambiguation": ""}} if namesakes else {}
    return {"title": title, "langlinks": [{"title": english}], **props}


async def _asked(search: PhotoSearch) -> PhotoWords:
    library = _Library()
    shelf = PhotoShelf(
        {PhotoSource.COMMONS: library}, EnglishWords("").of, PhotoMemory()
    )
    await shelf.search(search)
    return library.words[0]


@pytest.mark.parametrize(
    ("typed", "pages", "english", "is_portuguese"),
    [
        # Scenario: A Portuguese word on a page in English
        ("casa", [_article("Casa", "House")], "House", True),
        ("casa família", [_article("Casa", "House"), _article("Família", "Family")],
         "House Family", True),
        # Scenario: An English word on a page in English
        ("house", [_article("House", "House (disambiguation)", namesakes=True)],
         None, False),
        ("table", [_article("Table", "Board", namesakes=True)], None, False),
        ("pet", [_article("Pet", "Pet")], None, False),
        ("insurance", [], None, False),
    ],
)  # fmt: skip
async def test_words_typed_on_a_page_in_english(
    web: respx.MockRouter,
    typed: str,
    pages: list[Json],
    english: str | None,
    *,
    is_portuguese: bool,
) -> None:
    web.get(WIKIPEDIA).respond(json={"query": {"pages": pages}})
    wanted = PhotoWanted(name=typed, language="en").as_search()
    words = await _asked(wanted)
    assert (words.own, words.english) == (typed, english)
    assert words.is_portuguese is is_portuguese


async def test_a_program_that_knows_its_words_asks_nobody(
    web: respx.MockRouter,
) -> None:
    asked = web.get(WIKIPEDIA).respond(json={})
    words = await _asked(PhotoSearch("casa", portuguese=False))
    assert words == PhotoWords("casa", is_portuguese=False)
    assert not asked.called


def _commons(request: Request) -> Response:
    """Two photos named after the word that was searched."""
    word = request.url.params["gsrsearch"].rpartition(" ")[2]
    info = {
        "url": "https://upload.wikimedia.org/full.jpg",
        "thumburl": _THUMB,
        "descriptionurl": "https://commons.wikimedia.org/wiki/File:A.jpg",
        "width": 2000,
        "height": 3000,
        "mime": "image/jpeg",
        "extmetadata": {
            "LicenseShortName": {"value": "CC0"},
            "Artist": {"value": "Ana"},
        },
    }
    pages = [
        {"title": f"File:{word} {at}.jpg", "index": at, "imageinfo": [info]}
        for at in (1, 2)
    ]
    return Response(200, json={"query": {"pages": pages}})


# Scenario: Things before namesakes
@pytest.mark.parametrize(
    ("is_name", "order"),
    [
        (False, ["House 1", "House 2", "casa 1", "casa 2"]),
        (True, ["casa 1", "House 1", "casa 2", "House 2"]),
    ],
)
async def test_things_come_before_what_bears_their_name(
    web: respx.MockRouter, order: list[str], *, is_name: bool
) -> None:
    web.get(COMMONS_API).mock(side_effect=_commons)
    words = PhotoWords("casa", "House", is_name=is_name)
    found = await CommonsPhotos("").search(words, 0)
    assert [each.name for each in found.photos] == [
        f"File:{name}.jpg" for name in order
    ]
