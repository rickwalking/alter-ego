"""A photo on a company's slide: over HTTP, and in the files a browser makes.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/photo_for_drawing_ae0774.feature
"""

from __future__ import annotations

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from typing import cast

import pytest
from PIL import Image

from rag_backend.domain.constants.slop_rules import SLOP_BLUR
from tests.support.etiqueta_deck import (
    deck_page,
    export_deck,
    export_violations,
    reference_slides,
)
from tests.support.insurance_deployment import serve_insurance
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    Page,
    Studio,
    companies,
    studio,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

PICTURE = "a" * 32 + ".jpg"
RED = (220, 20, 20)
CREDIT = {
    "author": "A" * 60,
    "licence": "CC BY 3.0 br",
    "page": "https://commons.wikimedia.org/wiki/File:Casa.jpg",
}


def _photo(kind: str = "JPEG") -> bytes:
    written = BytesIO()
    Image.new("RGB", (800, 1000), RED).save(written, kind)
    return written.getvalue()


def _page(**backdrop: object) -> str:
    look = {"backdrop": {"picture": PICTURE, **backdrop}}
    slides = [replace(each, look=look) for each in reference_slides()]
    return deck_page(slides)


def _kept(folder: Path) -> None:
    chosen = folder / "images/chosen"
    chosen.mkdir(parents=True)
    (chosen / PICTURE).write_bytes(_photo())


# Scenario: A photo takes the place of the drawing
# Scenario: A very long name of an author
# Scenario: The photo is placed and filtered
@pytest.mark.parametrize("hd", [False, True])
@pytest.mark.parametrize(
    "backdrop",
    [
        {},
        {"credit": CREDIT},
        {"blur": 20, "zoom": 300, "brightness": 60},
        {"effect": "dots"},
    ],
)
async def test_the_files_are_made(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    backdrop: dict[str, object],
    *,
    hd: bool,
) -> None:
    serve_insurance(monkeypatch)
    _kept(tmp_path)
    files = await export_deck(_page(**backdrop), tmp_path, hd=hd)
    assert len(files) == 8
    if not backdrop:
        with Image.open(files[0]) as slide:
            red, green, blue = slide.convert("RGB").getpixel((
                slide.width // 2,
                slide.height // 4,
            ))
        assert red > 180
        assert max(green, blue) < 60


# Scenario: The template itself may not blur or shade
async def test_the_template_may_not_blur(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_insurance(monkeypatch)
    _kept(tmp_path)
    page = _page().replace(
        "</style>\n</head>", ".print{filter:blur(2px)}</style></head>"
    )
    found = await export_violations(page, tmp_path)
    assert SLOP_BLUR in {each.code for each in found}


async def _drawn(page: Page) -> str:
    answer = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
    assert answer.status_code == 200, answer.text
    return cast(str, answer.json()["page"])


# Scenario: The first photo of a company's carousel
# Scenario: The drawing comes back
async def test_a_company_puts_a_photo_on_a_slide_and_takes_it_back(
    studio: Studio,
) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    before = await _drawn(page)
    sent = await page.client.post(
        f"{page.url}/picture-choices/upload",
        files={"file": ("home.png", _photo("PNG"), "image/png")},
        headers=page.headers,
    )
    assert sent.status_code == 200, sent.text
    picture = sent.json()["picture"]
    look = {"backdrop": {"picture": picture}}
    saved = await page.put({"index": 3, "look": look})
    assert saved.status_code == 200, saved.text
    assert f"/files/images/chosen/{picture}" in await _drawn(page)
    await page.put({"index": 3, "look": {}})
    assert await _drawn(page) == before
