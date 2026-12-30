"""One search in every library: order, failures, the same photo and more photos.

Gherkin: tests/features/more_photo_sources_ae0812.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from dataclasses import replace

import pytest

from rag_backend.domain.models.slide_look import PhotoCredit
from rag_backend.modules.slide_editor.application import photo_shelf
from rag_backend.modules.slide_editor.application.photo_print import small_photo
from rag_backend.modules.slide_editor.application.photo_shelf import (
    MixedPhotos,
    PhotoMemory,
    PhotoSearch,
    PhotoShelf,
)
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo import (
    Photo,
    PhotoFile,
    PhotoSource,
)
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from tests.support.photo_answers import picture

COMMONS, OPENVERSE, NASA = (
    PhotoSource.COMMONS,
    PhotoSource.OPENVERSE,
    PhotoSource.NASA,
)
CREDIT = PhotoCredit(
    author="Ana", licence="CC0", page="https://commons.wikimedia.org/wiki/File:A.jpg"
)


def _photo(name: str, seed: int, size: tuple[int, int] = (330, 420)) -> Photo:
    file = PhotoFile("https://x.test/a.jpg", "image/jpeg", (2000, 3000))
    return Photo(name, CREDIT, picture(size, seed), file, name)


class Library:
    """Gives the same photos at any time and remembers what it was asked."""

    def __init__(self, *photos: Photo, more: int | None = None) -> None:
        self.photos: Sequence[Photo] = photos
        self.more, self.refuses, self.waits = more, "", 0.0
        self.asked: list[tuple[str, int]] = []

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        self.asked.append((words.in_english, offset))
        await asyncio.sleep(self.waits)
        if self.refuses:
            raise EditorRefusalError(self.refuses)
        return FoundPhotos(self.photos, self.more)

    async def photo(self, title: str, width: int) -> Photo | None:
        del width
        return next((each for each in self.photos if each.title == title), None)

    async def content(self, photo: Photo) -> bytes | None:
        return photo.small


class Clock:
    """A clock that a test moves."""

    def __init__(self) -> None:
        self.time = 1000.0

    def __call__(self) -> float:
        return self.time


async def _in_english(typed: str) -> PhotoWords:
    return PhotoWords(typed, {"café": "Coffee"}.get(typed))


def _shelf(clock: Clock | None = None, **libraries: Library) -> PhotoShelf:
    known = {PhotoSource(name): each for name, each in libraries.items()}
    return PhotoShelf(known, _in_english, PhotoMemory(clock or Clock()))


def _names(found: MixedPhotos) -> list[str]:
    return [each.photo.title for each in found.photos]


# Scenario: One search asks every library
async def test_the_libraries_take_turns_and_the_words_come_first() -> None:
    commons = Library(_photo("Rua", 1), _photo("Café 1", 2), _photo("Coffees", 3))
    openverse = Library(_photo("Um café", 4), _photo("Coffee icon", 5))
    found = await _shelf(commons=commons, openverse=openverse).search(
        PhotoSearch("café")
    )
    assert _names(found) == ["Um café", "Café 1", "Coffees", "Rua", "Coffee icon"]
    assert {each.source for each in found.photos} == {COMMONS, OPENVERSE}
    assert (found.after, found.silent) == (None, [])


# Scenario: Drawings among the photos
async def test_drawings_come_after_the_photos() -> None:
    screen = _photo("Café", 1)
    screen = replace(screen, file=replace(screen.file, mime="image/png"))
    commons = Library(screen, _photo("Café timeline", 2), _photo("Um café", 3))
    found = await _shelf(commons=commons).search(PhotoSearch("café"))
    assert _names(found) == ["Um café", "Café", "Café timeline"]


async def test_a_library_of_one_field_comes_up_less() -> None:
    commons = Library(*(_photo(f"Café {n}", n) for n in range(3)))
    nasa = Library(*(_photo(f"Coffee {n}", n + 5) for n in range(2)))
    found = await _shelf(nasa=nasa, commons=commons).search(PhotoSearch("café"))
    assert [each.source for each in found.photos][-1] == NASA
    assert [each.source for each in found.photos].count(NASA) == 2


# Scenario: One library does not answer
@pytest.mark.parametrize("slow", [False, True])
async def test_the_others_come_when_one_fails(
    monkeypatch: pytest.MonkeyPatch, *, slow: bool
) -> None:
    monkeypatch.setattr(photo_shelf, "_PATIENCE_SECONDS", 0.05)
    commons, openverse = Library(_photo("Café", 1), more=24), Library()
    openverse.waits, openverse.refuses = (
        (5.0, "") if slow else (0, "photos_unreachable")
    )
    shelf = _shelf(commons=commons, openverse=openverse)
    found = await shelf.search(PhotoSearch("café"))
    assert _names(found) == ["Café"]
    [silent] = found.silent
    assert (silent.source, silent.why) == (OPENVERSE, "photos_unreachable")
    assert found.after == "commons:24,openverse:0"


# Scenario: A slow library is asked again
async def test_what_comes_too_late_is_there_the_next_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(photo_shelf, "_PATIENCE_SECONDS", 0.05)
    commons, nasa = Library(_photo("Café", 1)), Library(_photo("Coffee", 2))
    commons.waits = 0.1
    shelf = _shelf(commons=commons, nasa=nasa)
    assert _names(await shelf.search(PhotoSearch("café"))) == ["Coffee"]
    await asyncio.sleep(0.3)
    assert len((await shelf.search(PhotoSearch("café"))).photos) == 2
    assert len(commons.asked) == 1


# Scenario: No library answers
async def test_nothing_at_all_is_a_refusal() -> None:
    commons = Library()
    commons.refuses = "photos_unreachable"
    with pytest.raises(EditorRefusalError) as refused:
        await _shelf(commons=commons).search(PhotoSearch("café"))
    assert refused.value.code == "photos_unreachable"


# Scenario: A library takes no more searches
async def test_a_library_that_had_enough_rests() -> None:
    clock, commons, openverse = Clock(), Library(_photo("Café", 1)), Library()
    openverse.refuses = "photos_used_up"
    shelf = _shelf(clock, commons=commons, openverse=openverse)
    for typed in ("café", "chá"):
        found = await shelf.search(PhotoSearch(typed))
        assert [each.why for each in found.silent] == ["photos_used_up"]
        assert found.after is None
    assert len(openverse.asked) == 1
    clock.time += 3601
    await shelf.search(PhotoSearch("chá"))
    assert len(openverse.asked) == 2


# Scenario: The same photo in two libraries
async def test_a_photo_in_two_sizes_is_shown_once() -> None:
    commons = Library(_photo("Café", 1), _photo("Café 2", 2))
    openverse = Library(_photo("Coffee", 1, (600, 764)))
    found = await _shelf(commons=commons, openverse=openverse).search(
        PhotoSearch("café")
    )
    assert _names(found) == ["Café", "Café 2"]


# Scenario: Many photos of one series
async def test_two_photos_of_a_series_are_enough() -> None:
    nasa = Library(*(_photo("Holiday Coffee", n) for n in range(6)))
    found = await _shelf(nasa=nasa).search(PhotoSearch("café"))
    assert len(found.photos) == 2


# Scenario: Only one library
async def test_only_the_chosen_library_is_asked() -> None:
    commons, nasa = Library(_photo("Café", 1)), Library(_photo("Coffee", 2))
    shelf = _shelf(commons=commons, nasa=nasa)
    found = await shelf.search(PhotoSearch("café", source=NASA))
    assert _names(found) == ["Coffee"]
    assert commons.asked == []
    assert shelf.sources == (COMMONS, NASA)
    missing = await shelf.search(PhotoSearch("café", source=PhotoSource.PEXELS))
    assert missing.photos == ()
    with pytest.raises(EditorRefusalError) as refused:
        await shelf.take(PhotoSource.PEXELS, "9")
    assert refused.value.code == "photo_not_free"


# Scenario: More photos
async def test_each_library_goes_on_where_it_stopped() -> None:
    commons, nasa = Library(_photo("Café", 1), more=24), Library(more=None)
    openverse = Library(more=3)
    shelf = _shelf(commons=commons, nasa=nasa, openverse=openverse)
    first = await shelf.search(PhotoSearch("café"))
    assert first.after == "commons:24,openverse:3"
    await shelf.search(PhotoSearch("café", after=first.after))
    assert [offset for _, offset in commons.asked] == [0, 24]
    assert [offset for _, offset in openverse.asked] == [0, 3]
    assert [offset for _, offset in nasa.asked] == [0]


# Scenario: The same search on the same day
async def test_a_search_is_kept_for_a_day() -> None:
    clock, commons = Clock(), Library(_photo("Café", 1))
    shelf = _shelf(clock, commons=commons)
    first = await shelf.search(PhotoSearch("café"))
    assert await shelf.search(PhotoSearch("café")) == first
    assert len(commons.asked) == 1
    clock.time += 86_401
    await shelf.search(PhotoSearch("café"))
    assert len(commons.asked) == 2


async def test_only_the_newest_searches_are_kept(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(photo_shelf, "_KEPT_SEARCHES", 1)
    commons = Library(_photo("Café", 1))
    shelf = _shelf(commons=commons)
    for typed in ("café", "chá", "café"):
        await shelf.search(PhotoSearch(typed))
    assert len(commons.asked) == 3


# Scenario: Portuguese words in an English library
async def test_english_words_are_not_translated() -> None:
    nasa = Library()
    shelf = _shelf(nasa=nasa)
    await shelf.search(PhotoSearch("café"))
    await shelf.search(PhotoSearch("café", portuguese=False))
    assert [words for words, _ in nasa.asked] == ["Coffee", "café"]


async def test_what_is_no_picture_is_not_shown() -> None:
    broken = Photo("Café", CREDIT, b"<svg/>", _photo("a", 1).file, "Café")
    assert (
        await _shelf(commons=Library(broken)).search(PhotoSearch("café"))
    ).photos == ()
    assert small_photo(picture((3000, 3000))) is None


@pytest.mark.parametrize(
    ("words", "about", "there"),
    [
        (PhotoWords("vacina"), "Chegada das Vacinas", True),
        (PhotoWords("saúde mental"), "SAUDE e bem-estar mental", True),
        (PhotoWords("saúde mental"), "saúde", False),
        (PhotoWords("reunião", "Meeting"), "Tethys Meets Dione", False),
        (PhotoWords("sol"), "solar", False),
        (PhotoWords("sol"), "sols", True),
        (PhotoWords("de"), "de", False),
    ],
)
def test_whether_a_photo_says_the_words(
    words: PhotoWords, about: str, *, there: bool
) -> None:
    assert words.are_in(about) is there


# Scenario: A program takes a photo
async def test_a_photo_is_taken_without_an_editor() -> None:
    shelf = _shelf(nasa=Library(_photo("Coffee", 1)))
    [first] = (await shelf.search(PhotoSearch("café"))).photos
    taken = await shelf.take(first.source, first.photo.title)
    assert taken.credit == CREDIT
    assert (taken.content[:4], taken.suffix) == (b"RIFF", ".webp")
