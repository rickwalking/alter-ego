"""What is asked of Wikimedia Commons, and which of its photos may be used.

Gherkin: tests/features/real_photos_ae0765.feature
"""

from __future__ import annotations

from collections.abc import Iterator

import httpx
import pytest
import respx

from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_MAX_BYTES
from rag_backend.modules.slide_editor.application.photos import fetch_photo
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo import (
    PhotoTerms,
    credit_for,
    is_large_enough,
    plain_words,
)
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from rag_backend.modules.slide_editor.infrastructure import commons_photos
from rag_backend.modules.slide_editor.infrastructure.commons_photos import (
    COMMONS_API,
    CommonsPhotos,
)

SITE = "https://studio.test"
PAGE = "https://commons.wikimedia.org/wiki/File:Ada.jpg"
THUMB = "https://thumb.wikimedia.org/ada.jpg"
Json = dict[str, object]


_SAID = (
    *("LicenseShortName", "Artist", "Attribution", "NonFree"),
    *("ImageDescription", "Categories"),
)


def _page(**changes: object) -> Json:
    said = {"LicenseShortName": "CC BY 2.0", "Artist": "<a href='x'>Ana Reis</a>"}
    said |= {name: str(changes.pop(name)) for name in _SAID if name in changes}
    info = {
        "url": "https://upload.wikimedia.org/full.jpg",
        "thumburl": THUMB,
        "descriptionurl": PAGE,
        "width": 2000,
        "height": 3000,
        "mime": "image/jpeg",
        "extmetadata": {name: {"value": value} for name, value in said.items()},
        **{key: changes.pop(key) for key in tuple(changes) if key not in _OF_PAGE},
    }
    return {"title": "File:Ada.jpg", "index": 1, "imageinfo": [info], **changes}


_OF_PAGE = ("title", "index", "imageinfo")


def _answer(*pages: Json, **more: object) -> httpx.Response:
    return httpx.Response(200, json={"query": {"pages": list(pages)}, **more})


@pytest.fixture
def commons(monkeypatch: pytest.MonkeyPatch) -> Iterator[respx.MockRouter]:
    monkeypatch.setattr(commons_photos, "_PAUSE_SECONDS", 0)
    with respx.mock(assert_all_called=False) as router:
        router.get(THUMB).respond(200, content=b"small")
        yield router


# Scenario: A photo is found
async def test_the_photos_come_in_order_with_their_authors(
    commons: respx.MockRouter,
) -> None:
    second = _page(title="File:B.jpg", index=2, LicenseShortName="CC0")
    commons.get(COMMONS_API).mock(
        return_value=_answer(second, _page(), **{"continue": {"gsroffset": 24}})
    )
    found = await CommonsPhotos(SITE).search(PhotoWords("Ada"), 0)
    assert [each.title for each in found.photos] == ["File:Ada.jpg", "File:B.jpg"]
    assert found.next_offset == 24
    first = found.photos[0]
    assert first.credit.model_dump() == {
        "author": "Ana Reis",
        "licence": "CC BY 2.0",
        "page": PAGE,
    }
    assert first.small == b"small"


async def test_what_the_page_says_counts_as_words_of_the_photo(
    commons: respx.MockRouter,
) -> None:
    said = {
        "ImageDescription": "<p>The first <b>engine</b></p>" + "x" * 700,
        "Categories": "Machines|London",
    }
    commons.get(COMMONS_API).mock(return_value=_answer(_page(**said)))
    photo = (await CommonsPhotos(SITE).search(PhotoWords("engine"), 0)).photos[0]
    assert photo.name == "File:Ada.jpg"
    assert PhotoWords("first engine london").are_in(photo.about)
    assert len(photo.about) < 700


@pytest.mark.parametrize(
    "changes",
    [
        {"LicenseShortName": "CC BY-SA 4.0"},
        {"LicenseShortName": "CC BY-NC 2.0"},
        {"LicenseShortName": "CC BY-ND 2.0"},
        {"LicenseShortName": "GFDL"},
        {"LicenseShortName": ""},
        {"Artist": ""},
        {"Artist": "a" * 61},
        {"NonFree": "true"},
        {"mime": "image/tiff"},
        {"width": 719},
        {"height": 899},
        {"imageinfo": []},
        {"thumburl": "https://elsewhere.test/a.jpg"},
        {"thumburl": "http://thumb.wikimedia.org/ada.jpg"},
    ],
)
async def test_a_photo_that_may_not_be_used_is_left_out(
    commons: respx.MockRouter, changes: Json
) -> None:
    commons.get(COMMONS_API).mock(return_value=_answer(_page(**changes)))
    found = await CommonsPhotos(SITE).search(PhotoWords("Ada"), 0)
    assert found.photos == ()
    assert found.next_offset is None


@pytest.mark.parametrize("answer", [404, httpx.ConnectError("no")])
async def test_a_photo_without_its_small_one_is_left_out(
    commons: respx.MockRouter, answer: int | Exception
) -> None:
    failed = httpx.Response(answer) if isinstance(answer, int) else None
    commons.get(THUMB).mock(return_value=failed, side_effect=None if failed else answer)
    commons.get(COMMONS_API).mock(return_value=_answer(_page()))
    assert (await CommonsPhotos(SITE).search(PhotoWords("Ada"), 0)).photos == ()


# Scenario: What Commons learns
async def test_only_the_words_and_the_address_are_sent(
    commons: respx.MockRouter,
) -> None:
    asked = commons.get(COMMONS_API).mock(return_value=_answer(_page()))
    await CommonsPhotos(SITE).search(
        PhotoWords(' Jean-Luc: "Ada" | haslicense:sharealike'), 24
    )
    request = asked.calls.last.request
    assert request.headers["user-agent"] == f"CarouselStudioBot/1.0 ({SITE})"
    assert "cookie" not in request.headers
    params = request.url.params
    assert params["gsrsearch"] == (
        "filetype:bitmap haslicense:attribution|unrestricted filew:>719 fileh:>899 "
        "Jean-Luc Ada haslicense sharealike"
    )
    assert params["gsroffset"] == "24"


async def test_without_an_address_only_the_program_is_named(
    commons: respx.MockRouter,
) -> None:
    asked = commons.get(COMMONS_API).mock(return_value=_answer())
    await CommonsPhotos("").search(PhotoWords("Ada"), 0)
    agent = asked.calls.last.request.headers["user-agent"]
    assert agent == "CarouselStudioBot/1.0"


@pytest.mark.parametrize("name", [':"|', "%%%", "- ."])
async def test_signs_alone_are_not_searched(
    commons: respx.MockRouter, name: str
) -> None:
    asked = commons.get(COMMONS_API)
    assert (await CommonsPhotos(SITE).search(PhotoWords(name), 0)).photos == ()
    assert not asked.called


# Scenario: Wikimedia Commons is busy
async def test_a_busy_search_is_asked_again(commons: respx.MockRouter) -> None:
    busy = httpx.Response(200, json={"error": {"code": "too-busy"}})
    asked = commons.get(COMMONS_API).mock(
        side_effect=[busy, httpx.Response(503), _answer(_page())]
    )
    assert len((await CommonsPhotos(SITE).search(PhotoWords("Ada"), 0)).photos) == 1
    assert asked.call_count == 3


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(200, json={"error": {"code": "too-busy"}}),
        httpx.Response(429),
        httpx.Response(200, text="<html>"),
        httpx.ReadTimeout("slow"),
    ],
)
async def test_after_some_tries_it_says_so(
    commons: respx.MockRouter, answer: httpx.Response | Exception
) -> None:
    asked = commons.get(COMMONS_API).mock(side_effect=[answer] * 6)
    with pytest.raises(EditorRefusalError) as refused:
        await CommonsPhotos(SITE).search(PhotoWords("Ada"), 0)
    assert refused.value.code == "photos_unreachable"
    assert asked.call_count == 5


# Scenario: The author is named on the slide
@pytest.mark.parametrize(
    ("size", "widths"), [((2000, 3000), ["1920"]), ((6000, 4000), ["1920", "3840"])]
)
async def test_a_wide_photo_is_fetched_larger(
    commons: respx.MockRouter, size: tuple[int, int], widths: list[str]
) -> None:
    asked = commons.get(COMMONS_API).mock(
        return_value=_answer(_page(width=size[0], height=size[1]))
    )
    photo, content = await fetch_photo(CommonsPhotos(SITE), "File:Ada.jpg")
    assert (photo.title, content) == ("File:Ada.jpg", b"small")
    assert [call.request.url.params["iiurlwidth"] for call in asked.calls] == widths
    assert asked.calls.last.request.url.params["titles"] == "File:Ada.jpg"


async def test_a_photo_too_large_is_fetched_smaller(commons: respx.MockRouter) -> None:
    large = "https://upload.wikimedia.org/large.jpg"
    commons.get(large).respond(200, content=b"x" * (CREATOR_ASSET_MAX_BYTES + 1))
    wide = {"width": 6000, "height": 4000}
    commons.get(COMMONS_API).mock(
        side_effect=[_answer(_page(**wide)), _answer(_page(**wide, thumburl=large))]
    )
    _, content = await fetch_photo(CommonsPhotos(SITE), "File:Ada.jpg")
    assert content == b"small"


# Scenario: The licence changed
@pytest.mark.parametrize(
    "answer",
    [
        _answer(_page(LicenseShortName="CC BY-SA 4.0")),
        _answer({"title": "File:Ada.jpg", "missing": True}),
        _answer(_page(thumburl="https://elsewhere.test/a.jpg")),
    ],
)
async def test_a_photo_no_longer_free_is_refused(
    commons: respx.MockRouter, answer: httpx.Response
) -> None:
    commons.get(COMMONS_API).mock(return_value=answer)
    with pytest.raises(EditorRefusalError) as refused:
        await fetch_photo(CommonsPhotos(SITE), "File:Ada.jpg")
    assert refused.value.code == "photo_not_free"


async def test_a_file_that_does_not_come_is_told(commons: respx.MockRouter) -> None:
    commons.get(COMMONS_API).mock(return_value=_answer(_page()))
    commons.get(THUMB).respond(503)
    with pytest.raises(EditorRefusalError) as refused:
        await fetch_photo(CommonsPhotos(SITE), "File:Ada.jpg")
    assert refused.value.code == "photos_unreachable"


def _terms(licence: str, author: str = "Ana", wanted: str = "") -> PhotoTerms:
    return PhotoTerms(author=author, wanted_credit=wanted, licence=licence, page=PAGE)


@pytest.mark.parametrize(
    ("terms", "author"),
    [
        (_terms("CC BY 4.0"), "Ana"),
        (_terms("CC BY 2.5 ar"), "Ana"),
        (_terms("CC BY 4.0", wanted="Ana Reis / Folha"), "Ana Reis / Folha"),
        (_terms("CC0", author=""), "Wikimedia Commons"),
        (_terms("Public domain", author="a" * 60), "a" * 60),
        (_terms("Public domain", author="a" * 61), "a" * 59 + "…"),
    ],
)
def test_who_is_named(terms: PhotoTerms, author: str) -> None:
    credit = credit_for(terms)
    assert credit is not None
    assert credit.author == author


def test_markup_is_read_as_a_person_sees_it() -> None:
    markup = (
        '<a href="x">Phil&nbsp;Glockner</a> from\n Rio'
        '<span style="display: none;">Unknown</span><style>.a{}</style> &amp; Co'
    )
    assert plain_words(markup) == "Phil Glockner from Rio & Co"


def test_the_least_size() -> None:
    assert is_large_enough((720, 900))
    assert not is_large_enough((719, 900))
    assert not is_large_enough((720, 899))
