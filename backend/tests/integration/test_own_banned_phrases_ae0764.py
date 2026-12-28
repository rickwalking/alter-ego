"""The owner's banned phrases, named while they edit and never in the way.

Gherkin: tests/features/own_banned_phrases_ae0764.feature
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from PIL import Image

from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
)
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    Json,
    Page,
    Studio,
    companies,
    studio,
    titled,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

CODE = "own_banned_phrase"
BANNED = ["jornada", "game changer", "divisor de águas", "  "]
SAID = "A jornada de cada um"


async def _voiced(page: Page) -> Page:
    """``page`` of a carousel with a voice that bans phrases."""
    async with get_session_maker()() as session:
        persona = PersonaProfileModel(name="Voz", forbidden_phrases=BANNED)
        session.add(persona)
        await session.flush()
        project = await session.get(CarouselProjectModel, page.project_id)
        assert project is not None
        project.persona_id = persona.id
        await session.commit()
    await page.load()
    return page


def _warned(page: Page) -> list[tuple[object, ...]]:
    issues = cast(list[Json], page.seen["issues"])
    return [
        (each["slide_index"], each["locale"], each["field"], each["message"])
        for each in issues
        if each["code"] == CODE and each["blocking"] is False
    ]


async def _save(page: Page, *slides: Json) -> None:
    saved = await page.put(*slides)
    assert saved.status_code == 200, saved.text


def _said(phrases: str) -> str:
    return f"On your list of banned phrases: {phrases}"


# Scenario: Named wherever it is written
async def test_it_is_named_in_every_text(studio: Studio) -> None:
    page = await _voiced(await studio.page(None, finished=True))
    assert _warned(page) == []
    slides = cast(list[Json], page.seen["slides"])
    for slide in slides:
        texts = cast(dict[str, dict[str, str]], slide["texts"])
        for language, own in texts.items():
            for path in own:
                await _save(
                    page,
                    {"index": slide["index"], "texts": {language: {path: SAID}}},
                )
                place = (slide["index"], language, path, _said("jornada"))
                assert place in _warned(page)
    paths = {place[2] for place in _warned(page)}
    assert {"heading", "closing_line"} <= paths
    assert any("[" in str(path) for path in paths)


# Scenario: Named wherever it is written
async def test_it_is_named_in_an_added_text(studio: Studio) -> None:
    page = await _voiced(await studio.page(None, finished=True))
    lists = {**cast(dict[str, Json], page.slide(3)["lists"]), "added": [""]}
    texts = {
        "pt": {"added[0].title": "Um divisor de águas"},
        "en": {"added[0].title": "A game changer"},
    }
    await _save(page, {"index": 3, "lists": lists, "texts": texts})
    assert _warned(page) == [
        (3, "pt", "added[0].title", _said("divisor de águas")),
        (3, "en", "added[0].title", _said("game changer")),
    ]


# Scenario: Written another way
# Scenario: Part of a longer word
@pytest.mark.parametrize(
    ("text", "named"),
    [
        ("A JORNADA", "jornada"),
        ("Divisor de aguas, dizem", "divisor de águas"),
        ("Um **game** changer na jornada", "jornada; game changer"),
        ("As jornadas e a sobrejornada", None),
    ],
)
async def test_how_it_is_written(studio: Studio, text: str, named: str | None) -> None:
    page = await _voiced(await studio.page(None, finished=True))
    await _save(page, titled(2, text))
    found = [(2, "pt", "heading", _said(named))] if named else []
    assert _warned(page) == found


# Scenario: Approved as it is
# Scenario: Taken out again
async def test_it_never_holds_the_slide(studio: Studio) -> None:
    page = await _voiced(await studio.page(None, finished=True))
    images = studio.folder / "images"
    images.mkdir(parents=True, exist_ok=True)
    for number in range(1, 11):
        _heavy(images / f"slide_{number}.jpg")
    await _save(page, titled(2, SAID))
    assert len(_warned(page)) == 1
    await _save(page, titled(2, "Outra coisa"))
    assert _warned(page) == []
    await _save(page, titled(2, SAID))
    await _save(page, {"index": 2, "approved": True})
    finished = await page.finish()
    assert finished.is_success, finished.text


def _heavy(path: Path) -> None:
    """A picture heavy enough to count as made."""
    Image.effect_noise((540, 675), 80).convert("RGB").save(path, "JPEG")


# Scenario: A company studio
async def test_a_company_keeps_its_own_rules(studio: Studio) -> None:
    page = await _voiced(await studio.page(TEST_COMPANY, finished=True))
    await _save(page, titled(2, SAID))
    assert _warned(page) == []


# Scenario: Without a voice
async def test_nothing_is_named_without_a_voice(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    await _save(page, titled(2, SAID))
    assert _warned(page) == []
