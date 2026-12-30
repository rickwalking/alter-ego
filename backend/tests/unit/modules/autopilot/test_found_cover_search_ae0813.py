"""Finding a photo: the libraries, the model that looks, the rounds.

Gherkin: tests/features/found_covers_ae0813.feature
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from io import BytesIO

import pytest
from langchain_core.messages import AIMessage
from PIL import Image

from rag_backend.domain.models.slide_look import PhotoCredit
from rag_backend.modules.autopilot.application import cover_finder
from rag_backend.modules.autopilot.application.cover_finder import (
    CoverFinder,
    PhotoQuery,
)
from rag_backend.modules.autopilot.domain.found_cover import (
    CoverSubject,
    KeywordSet,
    Link,
    Look,
    PhotoSeen,
)
from rag_backend.modules.autopilot.infrastructure import cover_eye, cover_photos
from rag_backend.modules.autopilot.infrastructure.cover_eye import ModelCoverEye
from rag_backend.modules.autopilot.infrastructure.cover_photos import ShelfCoverPhotos
from rag_backend.modules.autopilot.infrastructure.designed_cover import designed_cover
from rag_backend.modules.slide_editor.application.photo_shelf import (
    PhotoMemory,
    PhotoShelf,
)
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.constants import (
    CODE_PHOTOS_UNREACHABLE,
    CODE_PHOTOS_USED_UP,
)
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo import Photo, PhotoFile, PhotoSource
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from tests.support.found_covers import CHIP, RACKS, SUBJECT, look, photo_name
from tests.support.photo_answers import picture
from tests.support.scripted_chat_model import ScriptedChatModel

pytestmark = pytest.mark.unit
SIGN = 1234


@dataclass
class _Library:
    """A library that knows some photos and may be busy or used up."""

    photos: Sequence[Photo] = ()
    refusals: list[str] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        del offset
        self.asked.append(words.own)
        if self.refusals:
            raise EditorRefusalError(self.refusals.pop(0))
        return FoundPhotos(self.photos, None)

    async def photo(self, title: str, width: int) -> Photo | None:
        del title, width
        return None

    async def content(self, photo: Photo) -> bytes | None:
        return photo.small


def _photo(title: str, about: str = "", seed: int = 1) -> Photo:
    credit = PhotoCredit(
        author="Ana", licence="CC0", page=f"https://pixabay.com/{seed}"
    )
    file = PhotoFile("https://x.test/a.jpg", "image/jpeg", (2000, 3000))
    return Photo(title, credit, picture(seed=seed), file, f"{title}\n{about}")


async def _no_english(typed: str) -> PhotoWords:
    raise AssertionError(typed)


def _photos(**libraries: _Library) -> ShelfCoverPhotos:
    known = {PhotoSource(name): each for name, each in libraries.items()}
    return ShelfCoverPhotos(PhotoShelf(known, _no_english, PhotoMemory(lambda: 0.0)))


def _titles(found: Sequence[PhotoSeen]) -> list[str]:
    return [each.found.title for each in found]


# Scenario: A photo whose library does not say the words is not looked at
@pytest.mark.asyncio
async def test_only_photos_of_what_was_searched() -> None:
    commons = _Library((
        _photo("A cat", seed=1),
        _photo("GPU diagram.svg", "a drawing", seed=2),
        _photo("Card", "a GPU on a desk", seed=3),
        _photo("GPU.jpg", seed=4),
    ))
    found = await _photos(commons=commons).search(PhotoQuery(searches=(CHIP,)))
    assert _titles(found) == ["Card", "GPU.jpg"]
    assert found[0].found.source == "commons"


@pytest.mark.asyncio
async def test_portuguese_is_searched_when_english_finds_nothing() -> None:
    commons = _Library((_photo("Placa de vídeo"),))
    commons.photos = ()
    await _photos(commons=commons).search(PhotoQuery(searches=(CHIP,)))
    assert commons.asked == ["GPU", "placa de vídeo"]
    same = _Library()
    name = KeywordSet(pt="Acme", en="acme")
    await _photos(commons=same).search(PhotoQuery(searches=(name,)))
    assert same.asked == ["acme"]


# Scenario: Pixabay is never asked
@pytest.mark.asyncio
async def test_libraries_a_program_may_not_use_are_left_alone() -> None:
    every = {source.value: _Library() for source in PhotoSource}
    await _photos(**every).search(PhotoQuery(searches=(CHIP, RACKS), rare=True))
    asked = {name: len(library.asked) for name, library in every.items()}
    assert asked.pop("openverse") == 1
    assert asked.pop("commons") == asked.pop("pexels") == 4
    assert asked["pixabay"] == 0
    assert set(asked.values()) == {0}


@pytest.mark.asyncio
async def test_openverse_is_left_to_the_people_unless_it_is_needed() -> None:
    commons, openverse = _Library(), _Library()
    photos = _photos(commons=commons, openverse=openverse)
    await photos.search(PhotoQuery(searches=(CHIP,)))
    assert openverse.asked == []


@pytest.mark.asyncio
async def test_a_busy_library_is_asked_once_more(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cover_photos, "LIBRARY_PAUSE_SECONDS", 0)
    busy = _Library((_photo("GPU"),), [CODE_PHOTOS_UNREACHABLE])
    found = await _photos(commons=busy).search(PhotoQuery(searches=(CHIP,)))
    assert _titles(found) == ["GPU"]
    down = _Library((_photo("GPU"),), [CODE_PHOTOS_UNREACHABLE] * 9)
    assert await _photos(commons=down).search(PhotoQuery(searches=(CHIP,))) == ()
    assert len(down.asked) == 4
    used = _Library((_photo("GPU"),), [CODE_PHOTOS_USED_UP] * 2)
    assert await _photos(commons=used).search(PhotoQuery(searches=(CHIP,))) == ()
    assert len(used.asked) == 1


@dataclass
class _Shelf:
    """Gives photos per round and remembers what was asked."""

    rounds: list[tuple[str, ...]]
    queries: list[PhotoQuery] = field(default_factory=list)
    broken: bool = False

    async def search(self, query: PhotoQuery) -> tuple[PhotoSeen, ...]:
        self.queries.append(query)
        await asyncio.sleep(0)
        if self.broken:
            raise RuntimeError("down")
        return tuple(
            PhotoSeen(found=photo_name(name), about=name, small=b"")
            for name in self.rounds.pop(0)
        )


@dataclass
class _Eye:
    """Says that photos with "good" in their name fit."""

    own: tuple[KeywordSet, ...] = (RACKS,)
    seen: list[str] = field(default_factory=list)

    async def searches(self, subject: CoverSubject) -> tuple[KeywordSet, ...]:
        del subject
        return self.own

    async def looks(
        self, subject: CoverSubject, photos: Sequence[PhotoSeen]
    ) -> tuple[Look, ...]:
        del subject
        self.seen += _titles(photos)
        return tuple(
            look(n, link=Link.SAME if "good" in photo.about else Link.LOOSE)
            for n, photo in enumerate(photos, 1)
        )


WISHED = replace(SUBJECT, keywords=(CHIP,))


@pytest.mark.asyncio
async def test_the_searches_of_the_bot_come_first() -> None:
    shelf, eye = _Shelf([("bad", "good 1", "good 2")]), _Eye()
    found = await CoverFinder(shelf, eye).find(WISHED)
    assert found == (photo_name("good 1"), photo_name("good 2"))
    assert shelf.queries == [PhotoQuery(searches=(CHIP,))]


# Scenario: The model writes searches when those of the bot find nothing
@pytest.mark.asyncio
async def test_the_model_searches_when_the_bot_found_nothing() -> None:
    shelf, eye = _Shelf([("bad",), ("bad", "good")]), _Eye()
    found = await CoverFinder(shelf, eye).find(WISHED)
    assert found == (photo_name("good"),)
    assert shelf.queries[1] == PhotoQuery(searches=(RACKS,), rare=True)
    assert eye.seen == ["bad", "good"]


@pytest.mark.asyncio
async def test_without_a_wish_the_model_writes_the_searches() -> None:
    shelf = _Shelf([(), ()])
    eye = _Eye(own=(CHIP, RACKS))
    assert await CoverFinder(shelf, eye).find(SUBJECT) == ()
    assert shelf.queries == [
        PhotoQuery(searches=(CHIP, RACKS)),
        PhotoQuery(searches=(CHIP,), rare=True),
    ]


@pytest.mark.asyncio
async def test_a_photo_of_an_earlier_cover_is_not_used_again() -> None:
    subject = replace(WISHED, shown_lately=frozenset({photo_name("good 1")}))
    shelf = _Shelf([("good 1", "good 2")])
    assert await CoverFinder(shelf, _Eye()).find(subject) == (photo_name("good 2"),)


# Scenario: A failed model or library does not stop the run
@pytest.mark.asyncio
async def test_a_failure_finds_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    assert await CoverFinder(_Shelf([], broken=True), _Eye()).find(WISHED) == ()
    assert await CoverFinder(_Shelf([]), _Eye(own=())).find(SUBJECT) == ()
    monkeypatch.setattr(cover_finder, "FIND_MAX_SECONDS", 0.0)
    assert await CoverFinder(_Shelf([("good",)]), _Eye()).find(WISHED) == ()


def _seen(number: int, **changes: object) -> dict[str, object]:
    return {
        "n": number,
        "shows": "an office",
        "medium": "photo",
        "people": "none",
        "faces": 0,
        "who": "",
        "others": [],
        "link": "same",
        "problem": "",
        "cover": 8,
        **changes,
    }


def _eye(*answers: object) -> tuple[ModelCoverEye, ScriptedChatModel]:
    replies = [
        AIMessage(content=a if isinstance(a, str) else json.dumps(a)) for a in answers
    ]
    model = ScriptedChatModel(replies=replies)
    return ModelCoverEye(model), model


TWO = tuple(
    PhotoSeen(found=photo_name(name), about=name, small=picture(seed=seed))
    for seed, name in enumerate(("one", "two"))
)


@pytest.fixture
def sign_first(monkeypatch: pytest.MonkeyPatch) -> None:
    """The sign has a known number and is the first picture."""
    picks = iter([SIGN - 1000, 0])
    monkeypatch.setattr(cover_eye.secrets, "randbelow", lambda _below: next(picks))


@pytest.mark.asyncio
@pytest.mark.usefixtures("sign_first")
async def test_the_model_looks_at_every_photo() -> None:
    answer = {"sign": SIGN, "pictures": [_seen(2), {"n": "?"}, _seen(3), _seen(9)]}
    eye, model = _eye(f"```json\n{json.dumps(answer)}\n```")
    looks = await eye.looks(SUBJECT, TWO)
    assert [each.number for each in looks] == [1, 2]
    asked = model.seen[0]
    assert asked.count("data:image/jpeg;base64,") == 3
    assert "Acme lança o modelo Falcão 2" in asked
    assert "1. the sign" in asked


# Scenario: A model that cannot see is noticed
@pytest.mark.asyncio
@pytest.mark.usefixtures("sign_first")
@pytest.mark.parametrize(
    "answer",
    [
        {"sign": "0000", "pictures": [_seen(2)]},
        {"pictures": [_seen(2)]},
        "I cannot see pictures.",
        "",
    ],
)
async def test_a_model_that_cannot_read_the_sign_counts_for_nothing(
    answer: object,
) -> None:
    eye, _model = _eye(answer)
    assert await eye.looks(SUBJECT, TWO) == ()


@pytest.mark.asyncio
async def test_the_model_writes_searches() -> None:
    good, empty = {"pt": "chip", "en": "chip"}, {"pt": "", "en": "x"}
    eye, _model = _eye({"searches": [good, empty, *[good] * 9]}, "no", "{}")
    assert await eye.searches(SUBJECT) == (KeywordSet(pt="chip", en="chip"),) * 4
    assert await eye.searches(SUBJECT) == ()
    assert await eye.searches(SUBJECT) == ()


@pytest.mark.asyncio
async def test_a_model_that_fails_says_nothing() -> None:
    eye, _model = _eye()
    assert await eye.searches(SUBJECT) == ()
    assert await eye.looks(SUBJECT, TWO) == ()


def test_the_designed_cover_is_always_the_same_for_a_topic() -> None:
    drawn = [designed_cover(f"topic-{n}") for n in range(12)]
    assert designed_cover("topic-0") == drawn[0]
    assert len(set(drawn)) == len(drawn)
    with Image.open(BytesIO(drawn[0])) as opened:
        assert opened.size == (1080, 1350)
