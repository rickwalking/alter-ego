"""Company carousels with a design family: API, editor, browser checks and files.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/company_slide_designs_ae0804.feature
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, replace
from pathlib import Path

import pytest
from httpx import AsyncClient
from playwright.async_api import Browser, Page
from sqlalchemy import func, select

from rag_backend.api.routes.carousels.slide_editor_fit import unfit_texts
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
    drawn_colors,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.constants.visual_templates import FAMILY_TEMPLATES
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.external import playwright_export
from rag_backend.infrastructure.external import playwright_unreadable_text as reading
from rag_backend.infrastructure.external.playwright_clipped_text import clipped_slides
from rag_backend.infrastructure.external.playwright_export import _prepare_page
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    Painter,
    open_deck,
)
from tests.support.company_families import (
    LONG_NAME,
    MARK_FILE,
    MARK_SOURCE,
    PALETTES,
    company_profile,
    company_project,
    draw_company,
    with_notice,
)
from tests.support.company_users import company_user, signed_in
from tests.support.family_deck import CHOSEN_NAME, KINDS, DeckCase
from tests.support.family_pages import family_page, put_pictures, serve_fonts
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import slide_rows
from tests.support.slide_editor_pages import Studio, companies, studio, workflow

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

every_family = pytest.mark.parametrize("family", FAMILIES)
_URL = "/api/carousels"
_BODY = {
    "topic": "Quem recebe",
    "audience": "Adultos",
    "niche": "Seguros",
    "content_mode": "educational",
}
_SLIDE = ".ig-slide-inner"
_LONG_NOTICE = "Este conteúdo não substitui o contrato nem a sua leitura. " * 4


async def _count() -> int:
    async with get_session_maker()() as session:
        rows = select(func.count()).select_from(CarouselProjectModel)
        return int(await session.scalar(rows) or 0)


# Scenario: A company picks a family for one carousel
# Scenario: Any profile will do
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
@pytest.mark.parametrize("family", [*sorted(FAMILY_TEMPLATES), None])
async def test_a_company_picks_a_family(
    client: AsyncClient, companies: None, company: str, family: str | None
) -> None:
    headers = signed_in(await company_user(company))
    body = {**_BODY, "visual_template": family}
    made = await client.post(_URL, json=body, headers=headers)
    assert made.status_code == 201, made.text
    assert made.json()["visual_template"] == family
    again = await client.get(f"{_URL}/{made.json()['id']}", headers=headers)
    assert again.json()["visual_template"] == family


# Scenario: A name nobody offers
async def test_an_unknown_name_is_refused(client: AsyncClient, companies: None) -> None:
    headers = signed_in(await company_user(TEST_COMPANY))
    body = {**_BODY, "visual_template": "etiqueta"}
    assert (await client.post(_URL, json=body, headers=headers)).status_code == 422
    assert await _count() == 0


# Scenario: The editor of a company's carousel
# Scenario: The source of a claim
@every_family
async def test_the_editor_opens_it(studio: Studio, family: str) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    async with get_session_maker()() as session:
        stored = await session.get(CarouselProjectModel, page.project_id)
        assert stored is not None
        stored.visual_template = family
        project = stored.to_entity()
        await session.commit()
    seen = await page.load()
    assert seen["signature"]["website"] == ""
    assert "source_line" not in str(seen["slides"])
    url = f"{page.url}/drawing/pt"
    drawn = (await page.client.get(url, headers=page.headers)).json()
    assert drawn["palette"] == list(drawn_colors(FAMILIES[family], project))
    assert drawn["backgrounds"] is True
    assert f'data-family="{family}"' in drawn["page"]
    assert "Fonte:" in drawn["page"]
    assert "Vale o que está na sua apólice." in drawn["page"]


@dataclass(frozen=True)
class _Company:
    """What is unusual about a company, and the texts of its slides."""

    colors: str = "coral"
    language: str = "pt"
    longest: bool = False
    bare: bool = False
    photo: bool = False

    def __str__(self) -> str:
        found = [self.colors, self.language]
        found += [name for name in ("longest", "bare", "photo") if getattr(self, name)]
        return "-".join(found)


_COMPANIES = [
    *(_Company(colors) for colors in PALETTES),
    *(_Company(colors, photo=True) for colors in PALETTES),
    *(_Company(language=each, longest=True) for each in ("pt", "en")),
    *(_Company(language=each, longest=True, bare=True) for each in ("pt", "en")),
]


def _page_of(family: str, company: _Company) -> str:
    identity = {"creator_name": LONG_NAME} if company.longest else {}
    if company.bare:
        identity["avatar_asset"] = None
    profile = company_profile(company.colors, **identity)
    if company.longest:
        profile = with_notice(profile, _LONG_NOTICE.strip())
    chosen = {"backdrop": {"source": "picture", "picture": CHOSEN_NAME}}
    case = DeckCase(
        company.language,
        company.longest,
        real=not company.longest,
        look=chosen if company.photo else None,
    )
    return draw_company(company_project(family, profile), case)


# Scenario: The company's colours
# Scenario: A company without a logo and with a long name
# Scenario: The notice a company must show
@every_family
@pytest.mark.parametrize("company", _COMPANIES, ids=str)
async def test_every_text_fits_and_can_be_read(
    family: str, company: _Company, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_companies(monkeypatch)
    put_pictures(tmp_path, "#ffffff")
    shutil.copy(MARK_SOURCE, tmp_path / MARK_FILE)
    config = ExportConfig(template=family)
    html = _page_of(family, company)
    async with family_page(html, tmp_path, config) as page:
        await _prepare_page(page, config)
        assert await clipped_slides(page, _SLIDE) == frozenset()
        every = list(range(1, KINDS + 1))
        styled = reading.StyledPage(html, recolored=every, moved=[], config=config)
        assert await reading._judged(page, styled, _SLIDE) == frozenset()


@pytest.fixture
def _fonts_from_here(monkeypatch: pytest.MonkeyPatch) -> None:
    opened = playwright_export.open_page

    async def with_fonts(browser: Browser, config: ExportConfig) -> Page:
        page = await opened(browser, config)
        await serve_fonts(page)
        return page

    monkeypatch.setattr(playwright_export, "open_page", with_fonts)


# Scenario: Approval and files
@every_family
@pytest.mark.usefixtures("_fonts_from_here")
async def test_every_slide_is_approved_and_drawn(
    family: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_companies(monkeypatch)
    put_pictures(tmp_path)
    shutil.copy(MARK_SOURCE, tmp_path / MARK_FILE)
    project = company_project(family, company_profile())
    rows = slide_rows(project)
    project = replace(
        project, slide_count=len(rows), status="completed", output_dir=str(tmp_path)
    )
    deck = open_deck(CarouselSource(project, rows, {}))
    painter, slides = Painter(deck, bootstrap_strategies()), deck.current.slides

    class Editor:
        """What the fit check needs of an open editor."""

    editor = Editor()
    editor.deck, editor.painter = deck, painter
    every = {slide.index for slide in slides}
    assert await unfit_texts(editor, slides, every) == []
    config = ExportConfig(template=family, slide_count=len(rows))
    for language in deck.languages:
        page = painter.final_page(slides, language)
        export = playwright_export.PlaywrightExportService.export_slides
        assert len(await export(page, str(tmp_path), config)) == len(rows)
