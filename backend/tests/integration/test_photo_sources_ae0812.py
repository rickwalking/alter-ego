"""Search several photo libraries over HTTP and take a photo of one of them.

Gherkin: tests/features/more_photo_sources_ae0812.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import cast

import pytest
import respx
from httpx import Response

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.modules.slide_editor import bootstrap
from rag_backend.modules.slide_editor.application.photo_shelf import PhotoMemory
from rag_backend.modules.slide_editor.infrastructure.english_words import WIKIPEDIA
from rag_backend.modules.slide_editor.infrastructure.nasa_photos import NASA_SEARCH
from rag_backend.modules.slide_editor.infrastructure.openverse_photos import OPENVERSE
from rag_backend.modules.slide_editor.infrastructure.stock_photos import (
    PEXELS,
    PIXABAY,
)
from tests.support.photo_answers import (
    OPENVERSE_ID,
    nasa_item,
    nasa_page,
    openverse_image,
    openverse_page,
    pexels_photo,
    picture,
    pixabay_photo,
)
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

ROOT = Path(__file__).resolve().parents[3]
OPEN = ["commons", "openverse", "nasa", "cleveland"]
KEYS = ("PEXELS_API_KEY", "PIXABAY_API_KEY")
SETTINGS = (*KEYS, "OPENVERSE_CLIENT_ID", "OPENVERSE_CLIENT_SECRET")


@pytest.fixture
def web(companies: None, monkeypatch: pytest.MonkeyPatch) -> Iterator[respx.MockRouter]:
    """Openverse and NASA answer; Commons and the museum are down."""
    del companies
    memory = PhotoMemory()
    monkeypatch.setattr(bootstrap, "_photo_memory", lambda: memory)
    monkeypatch.setattr(
        "rag_backend.modules.slide_editor.infrastructure.commons_photos._PAUSE_SECONDS",
        0,
    )
    for name in SETTINGS:
        monkeypatch.setenv(name, "")
    get_settings.cache_clear()
    with respx.mock(assert_all_called=False, assert_all_mocked=True) as router:
        router.get(WIKIPEDIA).respond(json={"query": {}})
        router.get(url__startswith="https://commons.wikimedia.org/").respond(503)
        router.get(url__startswith="https://openaccess-api.cleveland").respond(503)
        router.get(NASA_SEARCH).respond(json=nasa_page(nasa_item(), more=True))
        router.get(f"{OPENVERSE}/images/{OPENVERSE_ID}/", name="again").respond(
            json=openverse_image()
        )
        router.get(f"{OPENVERSE}/images/").respond(
            json=openverse_page(openverse_image(title="Solar panels"))
        )
        router.get(url__regex=r"https://(api\.openverse|live\.static).*").respond(
            content=picture(seed=1)
        )
        router.get(url__startswith="https://images-assets.nasa.gov/").respond(
            content=picture(seed=2)
        )
        router.get(url__startswith="https://images.pexels.com/").respond(
            content=picture(seed=3)
        )
        router.get(url__startswith="https://pixabay.com/get/").respond(
            content=picture(seed=4)
        )
        router.get(f"{PEXELS}search").respond(json={"photos": [pexels_photo()]})
        router.get(PIXABAY).respond(json={"totalHits": 1, "hits": [pixabay_photo()]})
        yield router


async def _find(page: Page, **params: str) -> Response:
    return await page.client.get(
        f"{page.url}/photos",
        params={"name": "solar panels", **params},
        headers=page.headers,
    )


async def _take(page: Page, source: str, title: str) -> Response:
    return await page.client.post(
        f"{page.url}/photos",
        json={"source": source, "title": title, "rights_known": True},
        headers=page.headers,
    )


# Scenario: One library does not answer
# Scenario: Only one library
async def test_photos_of_those_that_answer_come(
    studio: Studio, web: respx.MockRouter
) -> None:
    del web
    page = await studio.page(None)
    found = (await _find(page)).json()
    assert [each["source"] for each in found["photos"]] == ["openverse", "nasa"]
    assert found["photos"][1]["name"] == "Solar Panels"
    assert found["sources"] == OPEN
    assert {(each["source"], each["why"]) for each in found["silent"]} == {
        ("commons", "photos_unreachable"),
        ("cleveland", "photos_unreachable"),
    }
    assert set(found["after"].split(",")) == {"commons:0", "nasa:1", "cleveland:0"}
    one = (await _find(page, source="nasa", language="en")).json()
    assert {each["source"] for each in one["photos"]} == {"nasa"}
    for wrong in ({"after": "x"}, {"source": "elsewhere"}, {"language": "fr"}):
        assert (await _find(page, **wrong)).status_code == 422


# Scenario: No library answers
async def test_nobody_answering_is_told(studio: Studio, web: respx.MockRouter) -> None:
    del web
    page = await studio.page(None)
    refused = await _find(page, source="commons")
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "photos_unreachable"


# Scenario: The photo is taken
async def test_a_photo_of_openverse_goes_on_a_slide_with_its_credit(
    studio: Studio, web: respx.MockRouter
) -> None:
    page = await studio.page(TEST_COMPANY)
    kept = (await _take(page, "openverse", OPENVERSE_ID)).json()
    assert kept["credit"]["author"] == "Ana Reis"
    look = {"backdrop": {"picture": kept["picture"]}}
    assert (await page.put({"index": 3, "look": look})).status_code == 200
    shown = cast(Json, cast(Json, page.slide(3)["look"])["backdrop"])
    assert shown["credit"] == kept["credit"]
    web.routes["again"].respond(json=openverse_image(license="by-nc"))
    refused = await _take(page, "openverse", OPENVERSE_ID)
    assert refused.json()["detail"]["code"] == "photo_not_free"


# Scenario: A library that needs a key
async def test_a_library_without_its_key_is_not_there(
    studio: Studio, web: respx.MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await studio.page(None)
    refused = await _take(page, "pexels", "9")
    assert refused.json()["detail"]["code"] == "photo_not_free"
    assert (await _find(page, source="pixabay")).json()["photos"] == []
    assert not any(call.request.url.host.endswith("pexels.com") for call in web.calls)
    for name in KEYS:
        monkeypatch.setenv(name, "a-key")
    get_settings.cache_clear()
    found = (await _find(page, language="en")).json()
    assert found["sources"] == ["commons", "pexels", "pixabay", *OPEN[1:]]
    credits = {each["source"]: each["credit"]["licence"] for each in found["photos"]}
    assert credits.items() >= {("pexels", "Pexels"), ("pixabay", "Pixabay")}
    assert "a-key" not in str(found)


@pytest.mark.parametrize("name", SETTINGS)
def test_a_deploy_hands_the_keys_on(name: str) -> None:
    deploy = (ROOT / ".github/workflows/deploy.yml").read_text("utf-8")
    compose = (ROOT / "docker-compose.prod.yml").read_text("utf-8")
    assert f"{name}=${{{{ secrets.{name} }}}}" in deploy
    assert f"{name}: ${{{name}:-}}" in compose
