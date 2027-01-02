"""The order of photos when all libraries are searched at once.

Gherkin: tests/features/research_and_texts_ae0827.feature
"""

from __future__ import annotations

from collections.abc import Sequence

import pytest
import respx
from httpx import Request, Response

from rag_backend.domain.models.slide_look import PhotoCredit
from rag_backend.modules.slide_editor.application.photo_shelf import (
    PhotoMemory,
    PhotoSearch,
    PhotoShelf,
)
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.domain.photo import Photo, PhotoFile, PhotoSource
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from rag_backend.modules.slide_editor.infrastructure.english_words import (
    WIKIPEDIA,
    EnglishWords,
)
from tests.support.photo_answers import picture

pytestmark = pytest.mark.unit

COMMONS, NASA, CLEVELAND = (
    PhotoSource.COMMONS,
    PhotoSource.NASA,
    PhotoSource.CLEVELAND,
)
CREDIT = PhotoCredit(
    author="Ana", licence="CC0", page="https://commons.wikimedia.org/wiki/File:A.jpg"
)
HOUSE = PhotoWords("casa", "House", is_certain=True)
MOON = PhotoWords("lua", "Moon", is_certain=True)
LAUNCH = PhotoWords("lançamento de foguete", "Rocket launch", is_certain=True)
CHURCH = PhotoWords("Sagrada Família", "Holy Family", is_name=True, is_certain=True)


class _Library:
    """Finds the photos it was made with."""

    def __init__(self, abouts: Sequence[str], seed: int) -> None:
        file = PhotoFile("https://x.test/a.jpg", "image/jpeg", (2000, 3000))
        self._photos = [
            Photo(about, CREDIT, picture((330, 420), seed + at), file, about)
            for at, about in enumerate(abouts)
        ]

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        del words, offset
        return FoundPhotos(self._photos, None)

    async def photo(self, title: str, width: int) -> Photo | None:
        raise NotImplementedError

    async def content(self, photo: Photo) -> bytes | None:
        raise NotImplementedError


async def _order(
    words: PhotoWords,
    found: dict[PhotoSource, list[str]],
    source: PhotoSource | None = None,
) -> list[str]:
    async def translate(typed: str) -> PhotoWords:
        del typed
        return words

    libraries = {
        each: _Library(abouts, at * 20)
        for at, (each, abouts) in enumerate(found.items())
    }
    shelf = PhotoShelf(libraries, translate, PhotoMemory())
    mixed = await shelf.search(PhotoSearch(words.own, source=source))
    return [each.photo.name for each in mixed.photos]


# Scenario: A library of one field in the search over all libraries
@pytest.mark.parametrize(
    ("words", "about", "is_first"),
    [
        (HOUSE, "Budget\nHouse Hearing\nRayburn House Office Building", False),
        (HOUSE, "House Hearing", False),
        (HOUSE, "Easter Egg\nHouse of Fabergé", False),
        (HOUSE, "The House", True),
        (HOUSE, "At home\nBuilding\nHouses", True),
        (MOON, "Nearside\nApollo\nMoon", True),
        (LAUNCH, "Lift-off\nRocket\nLaunch", True),
        (LAUNCH, "Lift-off\nRocket\nLaunch Pad", False),
        (CHURCH, "A Sagrada Família em Barcelona", True),
        (CHURCH, "The Holy Family", True),
        (CHURCH, "The Holy Family with Saint John", False),
    ],
)
@pytest.mark.parametrize("source", [NASA, CLEVELAND])
async def test_a_library_of_one_field_must_show_the_subject(
    words: PhotoWords, about: str, source: PhotoSource, *, is_first: bool
) -> None:
    said = words.english or words.own
    first, *others = general = [f"{said} 1", f"{said} 2", "Another thing"]
    order = await _order(words, {source: [about], COMMONS: general})
    title = about.partition("\n")[0]
    assert order == ([first, title, *others] if is_first else [*general, title])


# Scenario: A library of one field chosen by hand
async def test_a_library_chosen_by_hand_shows_all_it_found() -> None:
    abouts = ["House Hearing", "Minha casa", "The House"]
    found = {NASA: abouts, COMMONS: ["House"]}
    assert await _order(HOUSE, found, NASA) == abouts


# Scenario: Photos with only the Portuguese word
async def test_the_english_word_comes_before_the_portuguese_one() -> None:
    found = {
        COMMONS: ["Casa Batlló", "House 1", "House icon"],
        PhotoSource.OPENVERSE: ["Casa Milà", "House 2", "A casa, a house", "Home"],
    }
    assert await _order(HOUSE, found) == [
        *("House 1", "House 2", "A casa, a house", "Home"),
        *("Casa Batlló", "Casa Milà", "House icon"),
    ]


# Scenario: Many photos of one numbered series
async def test_the_rest_of_a_series_comes_after_the_others() -> None:
    pages = [f"House page {at}" for at in range(4)]
    found = {COMMONS: [*pages, "My house", "Casa"]}
    assert await _order(HOUSE, found) == [
        *(*pages[:2], "My house"),
        *(*pages[2:], "Casa"),
    ]
    assert await _order(HOUSE, found, COMMONS) == [*pages, "My house", "Casa"]


# Scenario: A picture that somebody imagined
async def test_an_idea_of_an_artist_comes_after_the_photos() -> None:
    found = {
        NASA: ["Moon to Mars\nMoon\nArtist Concept", "Nearside\nMoon"],
        COMMONS: ["Moon 1", "Lua 1"],
    }
    order = await _order(MOON, found)
    assert order == ["Moon 1", "Nearside", "Lua 1", "Moon to Mars"]


@pytest.mark.parametrize(
    "words",
    [
        PhotoWords("casa", "House", is_name=True, is_certain=True),
        PhotoWords("casa", "House"),
        PhotoWords("casa"),
    ],
)
async def test_a_name_or_a_doubtful_word_keeps_its_own(words: PhotoWords) -> None:
    found = {COMMONS: ["Casa 1", "Casa 2"]}
    assert await _order(words, found) == ["Casa 1", "Casa 2"]
    found = {COMMONS: ["Casa 1", "House 1"]}
    if words.english:
        assert await _order(words, found) == ["Casa 1", "House 1"]


# Scenario: A Portuguese word with several meanings
@pytest.mark.parametrize(
    ("meanings", "english"),
    [
        ({"Trabalho (física)": "Work (physics)",
          "Trabalho (economia)": "Work (human activity)"}, "Work"),
        ({"Trabalho (física)": "Work (physics)"}, None),
        ({"Trabalho (física)": "Work (physics)", "Trabalho (filme)": "Labour"}, None),
        ({"Trabalho (física)": "Work (physics)", "Trabalho de casa": "Work"}, None),
        ({}, None),
    ],
)  # fmt: skip
async def test_a_word_that_two_meanings_share(
    meanings: dict[str, str], english: str | None
) -> None:
    def answer(request: Request) -> Response:
        if "titles" in request.url.params:
            pages: list[dict[str, object]] = [
                {"title": "Trabalho", "pageprops": {"disambiguation": ""}}
            ]
        else:
            assert request.url.params["gpssearch"] == "Trabalho ("
            pages = [
                {"title": title, "langlinks": [{"title": each}]}
                for title, each in meanings.items()
            ]
        return Response(200, json={"query": {"pages": pages}})

    with respx.mock:
        respx.get(WIKIPEDIA).mock(side_effect=answer)
        words = await EnglishWords("").of("trabalho")
    assert words.english == english
    assert words.was_portuguese is (english is not None)


async def test_a_word_without_an_article_is_asked_for_once() -> None:
    with respx.mock:
        asked = respx.get(WIKIPEDIA).respond(json={"query": {"pages": []}})
        assert (await EnglishWords("").of("xyz")).english is None
        assert asked.call_count == 1
