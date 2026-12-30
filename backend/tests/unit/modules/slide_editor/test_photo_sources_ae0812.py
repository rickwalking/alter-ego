"""What the photo libraries are asked, and which of their photos may be used.

Gherkin: tests/features/more_photo_sources_ae0812.feature
"""

from __future__ import annotations

from collections.abc import Iterator

import httpx
import pytest
import respx
from pydantic import SecretStr

from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_MAX_BYTES
from rag_backend.modules.slide_editor.application.photos import (
    PhotoLibrary,
    fetch_photo,
)
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from rag_backend.modules.slide_editor.infrastructure.cleveland_photos import (
    CLEVELAND,
    ClevelandPhotos,
)
from rag_backend.modules.slide_editor.infrastructure.english_words import (
    WIKIPEDIA,
    EnglishWords,
)
from rag_backend.modules.slide_editor.infrastructure.nasa_photos import (
    NASA_SEARCH,
    NasaPhotos,
)
from rag_backend.modules.slide_editor.infrastructure.openverse_photos import (
    OPENVERSE,
    OpenversePass,
    OpenversePhotos,
)
from rag_backend.modules.slide_editor.infrastructure.stock_photos import (
    PEXELS,
    PIXABAY,
    PexelsPhotos,
    PixabayPhotos,
)
from tests.support.photo_answers import (
    OPENVERSE_ID,
    Json,
    cleveland_work,
    nasa_item,
    nasa_page,
    openverse_image,
    openverse_page,
    pexels_photo,
    picture,
    pixabay_photo,
)

KEY = "a-key"
IMAGES = f"{OPENVERSE}/images/"
CAFE = PhotoWords("café", "Coffee")
PANEL = PhotoWords("painel solar", "Solar panel")
FILES = (
    r"https://(api\.openverse\.org/.*/thumb/|live\.staticflickr\.com|images-assets"
    r"|openaccess-cdn|images\.pexels|pixabay\.com/get|images\.rawpixel).*"
)


@pytest.fixture
def web() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=False) as router:
        router.get(url__regex=FILES, name="files").respond(200, content=picture())
        yield router


def openverse(client_id: str = "", secret: str = "") -> OpenversePhotos:
    return OpenversePhotos(OpenversePass(client_id, SecretStr(secret)))


def _answered(web: respx.MockRouter, name: str, *found: Json) -> PhotoLibrary:
    """The library ``name`` whose only answer has ``found``, by search or by name."""
    if name == "openverse":
        web.get(IMAGES).respond(json=openverse_page(*found, pages=2))
        web.get(f"{IMAGES}{OPENVERSE_ID}/").respond(json=found[0])
        return openverse()
    if name == "nasa":
        web.get(NASA_SEARCH).respond(json=nasa_page(*found, more=True))
        return NasaPhotos()
    if name == "cleveland":
        web.get(CLEVELAND).respond(json={"info": {"total": 40}, "data": list(found)})
        web.get(f"{CLEVELAND}7").respond(json={"data": found[0]})
        return ClevelandPhotos()
    if name == "pexels":
        web.get(f"{PEXELS}search").respond(
            json={"photos": list(found), "next_page": "x"}
        )
        web.get(f"{PEXELS}photos/9").respond(json=found[0])
        return PexelsPhotos(SecretStr(KEY))
    web.get(PIXABAY).respond(json={"totalHits": 40, "hits": list(found)})
    return PixabayPhotos(SecretStr(KEY))


ONE_EACH = [
    ("openverse", openverse_image(), PhotoWords("vacinas"), 1),
    ("nasa", nasa_item(), PANEL, 1),
    ("cleveland", cleveland_work(), CAFE, 24),
    ("pexels", pexels_photo(), CAFE, 1),
    ("pixabay", pixabay_photo(), CAFE, 1),
]
CREDITS = {
    "openverse": ("Ana Reis", "CC BY 2.0"),
    "nasa": ("NASA/Ana Reis", "Public domain"),
    "cleveland": ("Ana Reis / Cleveland Museum of Art", "CC0"),
    "pexels": ("Ana Reis", "Pexels"),
    "pixabay": ("ana", "Pixabay"),
}


# Scenario: One search asks every library
# Scenario: The photo is taken
@pytest.mark.parametrize(("name", "said", "words", "after"), ONE_EACH)
async def test_each_library_gives_photos_with_their_credit(
    web: respx.MockRouter, name: str, said: Json, words: PhotoWords, after: int
) -> None:
    library = _answered(web, name, said)
    found = await library.search(words, 0)
    [photo] = found.photos
    assert found.next_offset == after
    assert (photo.credit.author, photo.credit.licence) == CREDITS[name]
    assert photo.small == picture()
    taken, content = await fetch_photo(library, photo.title)
    assert (taken.credit, content) == (photo.credit, picture())


UNUSABLE = [
    *(("openverse", openverse_image(license=each)) for each in ("by-sa", "by-nc", "")),
    ("openverse", openverse_image(creator=None)),
    ("openverse", openverse_image(mature=True)),
    ("openverse", openverse_image(unstable__sensitivity=["sensitive_text"])),
    ("openverse", openverse_image(width=1024, height=683)),
    ("openverse", openverse_image(width=None)),
    ("openverse", openverse_image(source="wikimedia")),
    ("openverse", openverse_image(foreign_landing_url="https://elsewhere.test/1")),
    ("nasa", nasa_item(photographer="Ana Reis")),
    ("nasa", nasa_item(secondary_creator="NASA/JPL-Caltech/University of Arizona")),
    ("nasa", nasa_item(description="Solar panels. Credit: ESA/Hubble")),
    ("nasa", nasa_item(description="Solar panels. © Ana Reis")),
    ("nasa", nasa_item(title="Solar panel mission patch")),
    ("nasa", nasa_item(links=[])),
    ("cleveland", cleveland_work(share_license_status="Copyrighted")),
    ("cleveland", cleveland_work(share_license_status=None)),
    ("cleveland", cleveland_work(images=None)),
    ("cleveland", cleveland_work(title="Nude with a Coffee Pot")),
    ("pexels", pexels_photo(width=600)),
    ("pexels", pexels_photo(url="https://elsewhere.test/9")),
    ("pixabay", pixabay_photo(imageWidth=6000, imageHeight=4000)),
]


# Scenario: What may be used
@pytest.mark.parametrize(("name", "said"), UNUSABLE)
async def test_a_photo_that_may_not_be_used_is_left_out(
    web: respx.MockRouter, name: str, said: Json
) -> None:
    library = _answered(web, name, said)
    words = PANEL if name == "nasa" else CAFE
    assert (await library.search(words, 0)).photos == ()
    title = {"openverse": OPENVERSE_ID, "nasa": "KSC-1"}.get(name, str(said.get("id")))
    with pytest.raises(EditorRefusalError) as refused:
        await fetch_photo(library, title)
    assert refused.value.code == "photo_not_free"


async def test_a_work_too_large_to_take_is_left_out(web: respx.MockRouter) -> None:
    work = cleveland_work()
    images = work["images"]
    assert isinstance(images, dict)
    images["print"]["filesize"] = str(CREATOR_ASSET_MAX_BYTES + 1)
    library = _answered(web, "cleveland", work)
    assert (await library.search(CAFE, 0)).photos == ()


@pytest.mark.parametrize(
    ("name", "said"), [("nasa", nasa_item()), ("cleveland", cleveland_work())]
)
async def test_a_library_of_one_field_shows_only_what_was_asked(
    web: respx.MockRouter, name: str, said: Json
) -> None:
    found = await _answered(web, name, said).search(PhotoWords("reunião", "Meeting"), 0)
    assert found.photos == ()
    assert found.next_offset is not None


@pytest.mark.parametrize(
    "name", ["openverse", "nasa", "cleveland", "pexels", "pixabay"]
)
@pytest.mark.parametrize("title", ["../../secret", "a?b=c", "File:Ada.jpg"])
async def test_a_made_up_name_is_not_asked_for(
    web: respx.MockRouter, name: str, title: str
) -> None:
    said = next(each[1] for each in ONE_EACH if each[0] == name)
    library = _answered(web, name, said)
    assert await library.photo(title, 1920) is None
    assert not web.calls


@pytest.mark.parametrize(("name", "said", "words", "_"), ONE_EACH)
async def test_what_is_gone_is_not_free(
    web: respx.MockRouter, name: str, said: Json, words: PhotoWords, _: int
) -> None:
    library = _answered(web, name, said)
    [photo] = (await library.search(words, 0)).photos
    for route in web.routes:
        route.respond(404)
    assert await library.photo(photo.title, 1920) is None
    assert (await library.search(words, 0)).photos == ()


# Scenario: The credit of a library
async def test_a_free_photo_without_an_author_names_its_library(
    web: respx.MockRouter,
) -> None:
    address = "https://images.rawpixel.com/image_1300/a.jpg"
    said = openverse_image(
        creator=None,
        license="cc0",
        source="rawpixel",
        url=address,
        foreign_landing_url="https://www.rawpixel.com/image/1/a",
        width=4000,
        height=6000,
    )
    [photo] = (await _answered(web, "openverse", said).search(CAFE, 0)).photos
    assert (photo.credit.author, photo.credit.licence) == ("rawpixel", "CC0")
    assert photo.file.size == (866, 1300)
    nobody = nasa_item(photographer="")
    [photo] = (await _answered(web, "nasa", nobody).search(PANEL, 0)).photos
    assert photo.credit.author == "NASA/KSC"
    work = cleveland_work(creators=[{"description": "a" * 50}])
    [photo] = (await _answered(web, "cleveland", work).search(CAFE, 0)).photos
    assert photo.credit.author == "Cleveland Museum of Art"


# Scenario: What a library learns
@pytest.mark.parametrize(("name", "said", "words", "_"), ONE_EACH)
async def test_only_the_words_and_the_program_are_told(
    web: respx.MockRouter, name: str, said: Json, words: PhotoWords, _: int
) -> None:
    library = _answered(web, name, said)
    await fetch_photo(library, (await library.search(words, 0)).photos[0].title)
    for call in web.calls:
        assert call.request.headers["user-agent"] == "CarouselStudioBot/1.0"
        assert not {"cookie", "referer", "from"} & set(call.request.headers)
    for call in web.routes["files"].calls:
        assert "authorization" not in call.request.headers
        assert KEY not in str(call.request.url)


async def test_the_key_goes_with_the_question(web: respx.MockRouter) -> None:
    await _answered(web, "pexels", pexels_photo()).search(CAFE, 0)
    asked = web.calls[0].request
    assert asked.headers["authorization"] == KEY
    assert dict(asked.url.params)["locale"] == "pt-BR"
    await _answered(web, "pixabay", pixabay_photo()).search(CAFE, 2)
    params = next(c for c in web.calls if c.request.url.path == "/api/").request
    assert dict(params.url.params) == {
        "key": KEY,
        "image_type": "photo",
        "safesearch": "true",
        "q": "café",
        "lang": "pt",
        "orientation": "vertical",
        "per_page": "30",
        "page": "3",
    }


@pytest.mark.parametrize(
    "address",
    [
        "http://live.staticflickr.com/1.jpg",
        "https://live.staticflickr.com.elsewhere.test/1.jpg",
        "https://live.staticflickr.com@elsewhere.test/1.jpg",
        "https://live.staticflickr.com:8443/1.jpg",
        "https://127.0.0.1/1.jpg",
    ],
)
async def test_a_file_elsewhere_is_not_read(
    web: respx.MockRouter, address: str
) -> None:
    library = _answered(web, "openverse", openverse_image(url=address))
    with pytest.raises(EditorRefusalError) as refused:
        await fetch_photo(library, OPENVERSE_ID)
    assert refused.value.code == "photo_not_free"
    assert len(web.calls) == 1


async def test_a_file_is_not_followed_elsewhere(web: respx.MockRouter) -> None:
    library = _answered(web, "openverse", openverse_image())
    web.routes["files"].respond(302, headers={"location": "https://10.0.0.1/"})
    with pytest.raises(EditorRefusalError) as refused:
        await fetch_photo(library, OPENVERSE_ID)
    assert refused.value.code == "photos_unreachable"


async def test_openverse_is_asked_with_the_credentials_once(
    web: respx.MockRouter,
) -> None:
    library = openverse("an-id", "a-secret")
    web.get(IMAGES).respond(json=openverse_page())
    token = web.post(f"{OPENVERSE}/auth_tokens/token/").respond(
        json={"access_token": "a-token", "expires_in": 36000}
    )
    await library.search(
        PhotoWords("Avenida Paulista", "Paulista Avenue", is_name=True), 0
    )
    await library.search(CAFE, 1)
    assert token.call_count == 1
    first, second = (c.request for c in web.calls if c.request.method == "GET")
    assert first.headers["authorization"] == "Bearer a-token"
    assert (first.url.params["q"], second.url.params["q"]) == (
        "Avenida Paulista",
        "Coffee",
    )
    assert first.url.params["mature"] == "false"


# Scenario: A library takes no more searches
async def test_too_many_searches_and_a_failure_are_told_apart(
    web: respx.MockRouter,
) -> None:
    for status, code in ((429, "photos_used_up"), (503, "photos_unreachable")):
        web.get(IMAGES).respond(status)
        with pytest.raises(EditorRefusalError) as refused:
            await openverse().search(CAFE, 0)
        assert refused.value.code == code


async def test_the_type_of_a_file_is_read_from_the_file(web: respx.MockRouter) -> None:
    library = _answered(web, "openverse", openverse_image())
    web.routes["files"].respond(200, content=b"RIFF....WEBP")
    photo, _ = await fetch_photo(library, OPENVERSE_ID)
    assert photo.file.mime == "image/webp"


def _article(title: str, english: str | None) -> Json:
    return {"title": title, "langlinks": [{"title": english}] if english else []}


# Scenario: Portuguese words in an English library
@pytest.mark.parametrize(
    ("typed", "query", "words"),
    [
        (
            "café",
            {"pages": [_article("Café", "Coffee")]},
            PhotoWords("café", "Coffee"),
        ),
        (
            "cristo redentor",
            {"pages": [_article("Cristo Redentor", "Christ the Redeemer (statue)")]},
            PhotoWords("cristo redentor", "Christ the Redeemer", is_name=True),
        ),
        (
            "painel solar",
            {
                "redirects": [{"from": "Painel solar", "to": "Painel fotovoltaico"}],
                "pages": [_article("Painel fotovoltaico", "Solar panel")],
            },
            PhotoWords("painel solar", "Solar panel"),
        ),
        (
            "reunião de negócios",
            {
                "redirects": [{"from": "Negócios", "to": "Negócio"}],
                "pages": [
                    _article("Reunião", "Meeting"),
                    _article("Negócio", "Business"),
                ],
            },
            PhotoWords("reunião de negócios", "Meeting Business"),
        ),
        (
            "reunião esquisita",
            {"pages": [_article("Reunião", "Meeting")]},
            PhotoWords("reunião esquisita"),
        ),
        ("xyz", {"pages": [_article("Xyz", None)]}, PhotoWords("xyz")),
    ],
)
async def test_the_english_for_a_subject(
    web: respx.MockRouter, typed: str, query: Json, words: PhotoWords
) -> None:
    web.get(WIKIPEDIA).respond(json={"query": query})
    assert await EnglishWords("https://studio.test").of(typed) == words
    agent = web.calls.last.request.headers["user-agent"]
    assert agent == "CarouselStudioBot/1.0 (https://studio.test)"


async def test_without_wikipedia_the_own_words_are_used(web: respx.MockRouter) -> None:
    web.get(WIKIPEDIA).mock(side_effect=httpx.ReadTimeout("slow"))
    assert await EnglishWords("").of("café") == PhotoWords("café")
