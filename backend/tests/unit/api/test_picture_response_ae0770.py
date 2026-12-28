"""What the shared picture answer says when it cannot do what was asked.

Gherkin: tests/features/picture_caching_ae0770.feature
"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response
from PIL import Image

from rag_backend.api.picture_response import Picture, PictureResponse
from rag_backend.api.routes.carousels.public_feed import with_cover_versions
from rag_backend.application.services.carousel.picture_files import (
    preview_picture,
    slide_picture,
    studio_picture_versions,
    versioned_address,
    with_picture_versions,
)
from rag_backend.domain.models import CarouselProject

pytestmark = pytest.mark.unit


async def _ask(picture: Picture, query: str = "", **headers: str) -> Response:
    app = FastAPI()

    @app.get("/picture")
    async def _send() -> PictureResponse:
        return PictureResponse(picture)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        return await client.get(f"/picture{query}", headers=headers)


def _project(folder: Path | None) -> CarouselProject:
    return CarouselProject(
        topic="T",
        audience="A",
        niche="N",
        output_dir=str(folder) if folder else None,
    )


# Scenario: A picture that cannot be made small is sent as it is
async def test_what_cannot_be_small_is_sent_whole(tmp_path: Path) -> None:
    file = tmp_path / "slide.jpg"
    file.write_bytes(b"no picture")

    answer = await _ask(Picture(file=file, never_changes=True), "?w=264")

    assert answer.content == b"no picture"
    assert answer.headers["cache-control"] == "private, no-cache"
    assert answer.headers["content-type"] == "image/jpeg"


# Scenario: A picture at its present version is kept for good
async def test_an_address_that_names_the_content_needs_no_version(
    tmp_path: Path,
) -> None:
    file = tmp_path / "content.webp"
    Image.new("RGB", (1080, 1350)).save(file)
    picture = Picture(file=file, never_changes=True)

    for query in ("", "?w=264", "?w=640"):
        answer = await _ask(picture, query)
        assert answer.headers["cache-control"] == "private, max-age=31536000, immutable"
        assert answer.headers["content-length"] == str(len(answer.content))


async def test_a_part_of_a_picture_is_sent(tmp_path: Path) -> None:
    file = tmp_path / "slide.jpg"
    file.write_bytes(b"0123456789")

    answer = await _ask(Picture(file=file), Range="bytes=2-4")

    assert (answer.status_code, answer.content) == (206, b"234")


# Scenario: A slide that is made again has a new address
def test_only_addresses_of_this_carousel_get_a_version(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "slide_1.jpg").write_bytes(b"picture")
    base = f"/api/carousels/{project.id}/images/slide_1"

    named = str(versioned_address(project, f"{base}?lang=en&v=old"))

    assert named.startswith(f"{base}?lang=en&v=")
    assert "old" not in named
    for other in (
        f"/api/carousels/{uuid4()}/images/slide_1.jpg",
        "https://example.com/a.jpg",
        "",
        None,
        3,
    ):
        assert versioned_address(project, other) == other


def test_without_files_nothing_changes(tmp_path: Path) -> None:
    nothing = _project(None)
    tokens: dict[str, object] = {"images": {"hero": "/a.jpg"}}
    assert with_picture_versions(nothing, tokens) == tokens
    assert with_picture_versions(_project(tmp_path), {"images": None}) == {
        "images": None
    }
    assert with_picture_versions(_project(tmp_path), {"images": {}}) == {"images": {}}
    assert studio_picture_versions(nothing) == {}
    assert preview_picture(nothing, "pt", "slide_1.jpg") is None
    assert slide_picture(nothing, "pt", "slide_1.jpg") is None
    assert with_cover_versions(nothing) is nothing
