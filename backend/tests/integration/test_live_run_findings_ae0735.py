"""The pictures of the slides being edited.

Gherkin: tests/features/live_run_findings_ae0735.feature
"""

from __future__ import annotations

import re

import pytest

from rag_backend.domain.constants.carousel_workflow import PHASE_CONTENT
from tests.support.slide_editor_pages import Page, Studio, companies, studio, workflow

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

_SOURCE = re.compile(r'<img\b[^>]*?\bsrc="([^"]+)"')


async def _sources(page: Page) -> list[str]:
    drawn = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
    assert drawn.status_code == 200, drawn.text
    return [found for found in _SOURCE.findall(drawn.json()["page"]) if found]


# Scenario: A picture that is not made yet leaves its place empty
async def test_a_missing_picture_is_not_asked_for_and_not_kept(studio: Studio) -> None:
    page = await studio.page(None, phase=PHASE_CONTENT)
    sources = await _sources(page)
    assert sources
    assert not [source for source in sources if "/files/images/slide" in source]
    assert [source for source in sources if source.startswith("data:image/gif")]
    missing = await page.client.get(
        f"{page.url}/files/images/slide_3.jpg", headers=page.headers
    )
    assert missing.status_code == 404
    assert missing.headers["cache-control"] == "no-store"


# Scenario: A picture that exists is drawn
async def test_a_finished_picture_is_drawn(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    images = studio.folder / "images"
    images.mkdir(exist_ok=True)
    (images / "slide_3.jpg").write_bytes(b"picture")
    sources = await _sources(page)
    assert [
        source for source in sources if source.endswith("/files/images/slide_3.jpg")
    ]
    found = await page.client.get(
        f"{page.url}/files/images/slide_3.jpg", headers=page.headers
    )
    assert found.status_code == 200
    assert "max-age=60" in found.headers["cache-control"]
