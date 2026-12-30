"""People of several studios with a carousel open in the slide editor."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import pytest
from httpx import AsyncClient, Response

from rag_backend.domain.constants.carousel_workflow import PHASE_IMAGES
from rag_backend.infrastructure.config.settings import get_settings
from tests.support.company_users import admin_headers, company_user, signed_in
from tests.support.new_company import NEW_COMPANY, add_new_company
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor import (
    StillWorkflow,
    draw_pictures,
    review_state,
    still_workflow,
    stored_deck,
)

STUDIOS = (None, TEST_COMPANY, NEW_COMPANY)
HEADING = "Um título escrito agora"
Json = dict[str, object]


@pytest.fixture
def companies(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """The personal studio, a company it serves and one made up for the test."""
    add_new_company(monkeypatch, tmp_path)
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", f"{TEST_COMPANY},{NEW_COMPANY}")
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
def workflow(companies: None, monkeypatch: pytest.MonkeyPatch) -> StillWorkflow:
    del companies
    return still_workflow(monkeypatch)


@dataclass
class Page:
    """One person with the editor of one carousel open."""

    client: AsyncClient
    url: str
    headers: dict[str, str]
    seen: Json

    @property
    def project_id(self) -> str:
        return self.url.split("/")[3]

    @property
    def token(self) -> Json:
        return {key: self.seen[key] for key in ("revision", "based_on")}

    def slide(self, index: int) -> Json:
        return cast(list[Json], self.seen["slides"])[index - 1]

    async def load(self) -> Json:
        answer = await self.client.get(self.url, headers=self.headers)
        assert answer.status_code == 200, answer.text
        self.seen = answer.json()
        return self.seen

    async def put(self, *slides: Json) -> Response:
        """Save ``slides`` over the draft this page last saw."""
        body = {**self.token, "slides": list(slides)}
        answer = await self.client.put(self.url, json=body, headers=self.headers)
        if answer.is_success:
            self.seen = answer.json()
        return answer

    async def approve_all(self) -> None:
        slides = cast(list[Json], self.seen["slides"])
        sent = [
            {key: slide[key] for key in ("index", "sizes")} | {"approved": True}
            for slide in slides
        ]
        saved = await self.put(*sent)
        assert saved.status_code == 200, saved.text

    async def finish(self) -> Response:
        return await self.client.post(
            f"{self.url}/finish", json=self.token, headers=self.headers
        )


class Studio:
    """Stores carousels and opens them as the people of their studio."""

    def __init__(self, client: AsyncClient, still: StillWorkflow, folder: Path) -> None:
        self.client, self.still, self.folder = client, still, folder

    async def people(self, company: str | None) -> dict[str, str]:
        if company is None:
            return await admin_headers()
        return signed_in(await company_user(company))

    async def page(
        self,
        company: str | None,
        *,
        finished: bool = False,
        phase: str = PHASE_IMAGES,
        persona_id: str | None = None,
    ) -> Page:
        """A carousel whose pictures are there, or one at an earlier ``phase``."""
        if phase == PHASE_IMAGES and not finished:
            draw_pictures(self.folder)
        project_id = await stored_deck(
            company,
            self.folder,
            finished=finished,
            phase=phase,
            persona_id=persona_id,
        )
        if not finished:
            self.still.states[project_id] = review_state(company, phase)
        page = Page(
            self.client,
            f"/api/carousels/{project_id}/editor",
            await self.people(company),
            {},
        )
        await page.load()
        return page

    async def other_person(self, page: Page, company: str | None) -> Page:
        other = Page(self.client, page.url, await self.people(company), {})
        await other.load()
        return other


@pytest.fixture
async def studio(
    client: AsyncClient, workflow: StillWorkflow, tmp_path: Path
) -> AsyncIterator[Studio]:
    folder = tmp_path / "files"
    folder.mkdir()
    yield Studio(client, workflow, folder)


def titled(index: int, text: str = HEADING) -> Json:
    """Slide ``index`` with another title."""
    return {"index": index, "texts": {"pt": {"heading": text}}}


__all__ = [
    "HEADING",
    "STUDIOS",
    "Json",
    "Page",
    "Studio",
    "companies",
    "studio",
    "titled",
    "workflow",
]
