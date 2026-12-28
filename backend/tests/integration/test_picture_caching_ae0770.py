"""Who gets which picture, how long it is kept, and what 304 says.

Gherkin: tests/features/picture_caching_ae0770.feature
"""

from __future__ import annotations

import io
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest
from httpx import AsyncClient, Response
from PIL import Image

from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import CarouselStatus, User, UserRole
from rag_backend.modules.publishing import (
    SlideImageUrlRequest,
    build_public_slide_image_urls,
)
from tests.integration.carousel_consolidation.helpers import (
    create_carousel,
    create_minimal_carousel_artifacts,
    set_carousel_status,
    set_workflow_status,
)
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.integration.hook_photo_support import upload_photo
from tests.integration.saved_cover_support import CoverSeed, save_cover
from tests.support.slide_editor_pages import Studio, companies, studio, workflow

__all__ = ["companies", "studio", "workflow"]

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]

PRIVATE_KEPT = "private, max-age=31536000, immutable"
PRIVATE_ASKED = "private, no-cache"
PUBLIC_KEPT = "public, max-age=604800, s-maxage=300, immutable"
PUBLIC_ASKED = "public, no-cache"
SMALL = ".small"


@dataclass(frozen=True)
class Deck:
    """A finished carousel with its files in a folder of the test."""

    client: AsyncClient
    owner: User
    project_id: str
    folder: Path

    @property
    def base(self) -> str:
        return f"/api/carousels/{self.project_id}"

    async def get(self, address: str, **headers: str) -> Response:
        """As the owner."""
        return await self.client.get(
            address, headers={**auth_headers_for(self.owner), **headers}
        )

    async def visit(self, address: str, **headers: str) -> Response:
        """As a visitor who is not signed in."""
        self.client.cookies.clear()
        return await self.client.get(address, headers={"Authorization": "", **headers})

    async def opened(self) -> dict[str, object]:
        answer = await self.get(self.base)
        assert answer.status_code == 200, answer.text
        return dict(answer.json())

    async def addresses(self) -> list[str]:
        """The Portuguese slides as the carousel names them."""
        tokens = (await self.opened())["design_tokens"]
        assert isinstance(tokens, dict)
        return list(tokens["images"]["rendered_slides_pt"])

    async def publish(self) -> None:
        answer = await self.client.post(
            f"{self.base}/publish", headers=auth_headers_for(self.owner)
        )
        assert answer.status_code == 200, answer.text

    def remake(self, number: int, color: str = "blue") -> bytes:
        """Another picture for a slide, in every folder it lies in."""
        written = io.BytesIO()
        Image.new("RGB", (1080, 1350), color).save(written, "JPEG")
        for file in self.folder.rglob(f"slide_{number}.jpg"):
            file.write_bytes(written.getvalue())
        return written.getvalue()


@pytest.fixture
async def deck(client: AsyncClient, tmp_path: Path) -> Deck:
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    owner = await create_test_user("pictures@example.com", UserRole.EDITOR)
    project_id = await create_carousel(owner)
    folder = tmp_path / "deck"
    await create_minimal_carousel_artifacts(project_id, str(folder), slide_count=3)
    async with get_session_maker()() as session:
        model = await session.get(CarouselProjectModel, project_id)
        assert model is not None
        model.output_dir = str(folder)
        stored = f"/api/carousels/{project_id}/preview/images/slide_1.jpg?lang=pt"
        model.design_tokens = {
            "images": {"hero": stored, "slides": [], "rendered_slides_pt": [stored]}
        }
        await session.commit()
    await set_workflow_status(project_id, WORKFLOW_STATUS_APPROVED_FOR_PUBLISH)
    await set_carousel_status(project_id, CarouselStatus.COMPLETED)
    return Deck(client, owner, project_id, folder)


# Scenario: A picture at its present version is kept for good
async def test_the_present_version_is_kept(deck: Deck) -> None:
    address = (await deck.addresses())[0]
    assert "/preview/images/slide_1.jpg?lang=pt&v=" in address

    answer = await deck.get(address)

    assert answer.status_code == 200
    assert answer.headers["cache-control"] == PRIVATE_KEPT
    assert answer.headers["content-type"] == "image/jpeg"


# Scenario: An old or invented version keeps nothing
async def test_another_version_keeps_nothing(deck: Deck) -> None:
    before = (await deck.addresses())[0]
    remade = deck.remake(1)
    invented = f"{deck.base}/preview/images/slide_1.jpg?lang=pt&v=9-9"

    for address in (before, invented):
        answer = await deck.get(address)
        assert answer.content == remade
        assert answer.headers["cache-control"] == PRIVATE_ASKED


# Scenario: Without a version the browser asks each time
async def test_a_known_picture_is_not_sent_again(deck: Deck) -> None:
    address = f"{deck.base}/preview/images/slide_1.jpg"
    first = await deck.get(address)
    assert first.headers["cache-control"] == PRIVATE_ASKED

    for named in (
        first.headers["etag"],
        f'"other", W/{first.headers["etag"]}',
        "*",
    ):
        again = await deck.get(address, **{"If-None-Match": named})
        assert again.status_code == 304
        assert again.content == b""
        assert again.headers["etag"] == first.headers["etag"]
        assert again.headers["cache-control"] == PRIVATE_ASKED


# Scenario: A remade picture is sent again
async def test_a_remade_picture_is_sent(deck: Deck) -> None:
    address = f"{deck.base}/preview/images/slide_1.jpg"
    known = (await deck.get(address)).headers["etag"]
    remade = deck.remake(1)

    answer = await deck.get(address, **{"If-None-Match": known})

    assert answer.status_code == 200
    assert answer.content == remade


# Scenario: A slide that is made again has a new address
@pytest.mark.parametrize("public", [False, True])
async def test_a_remade_slide_has_a_new_address(deck: Deck, public: bool) -> None:
    if public:
        await deck.publish()
    before = await deck.addresses()
    deck.remake(2)

    after = await deck.addresses()

    assert [old == new for old, new in zip(before, after, strict=True)] == [
        True,
        False,
        True,
    ]


# Scenario: The studio learns which picture each slide has
async def test_the_studio_learns_the_versions(deck: Deck) -> None:
    versions = (await deck.opened())["picture_versions"]
    assert isinstance(versions, dict)
    assert set(versions) == {"pt", "en"}

    for language, named in versions.items():
        assert list(named) == ["slide_1.jpg", "slide_2.jpg", "slide_3.jpg"]
        for name, version in named.items():
            answer = await deck.get(
                f"{deck.base}/preview/images/{name}?lang={language}&v={version}"
            )
            assert answer.headers["cache-control"] == PRIVATE_KEPT


# Scenario: A private picture never says public
async def test_private_never_says_public(deck: Deck) -> None:
    kept = (await deck.addresses())[0]
    for address in (kept, f"{kept}&w=264", f"{deck.base}/preview/images/slide_1.jpg"):
        answer = await deck.get(address)
        again = await deck.get(address, **{"If-None-Match": answer.headers["etag"]})
        for each in (answer, again):
            assert each.headers["cache-control"].startswith("private")
            assert "public" not in each.headers["cache-control"]


# Scenario: A private picture never says public
async def test_an_editor_picture_is_private(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    images = studio.folder / "images"
    images.mkdir(exist_ok=True)
    (images / "slide_3.jpg").write_bytes(b"picture")
    address = f"{page.url}/files/images/slide_3.jpg"

    asked = await page.client.get(address, headers=page.headers)
    version = asked.headers["etag"].strip('"')
    kept = await page.client.get(f"{address}?v={version}", headers=page.headers)

    assert asked.headers["cache-control"] == PRIVATE_ASKED
    assert kept.headers["cache-control"] == PRIVATE_KEPT


# Scenario: 304 tells a stranger nothing
async def test_a_stranger_gets_the_same_refusal(deck: Deck) -> None:
    address = (await deck.addresses())[0]
    known = {"If-None-Match": (await deck.get(address)).headers["etag"]}
    stranger = await create_test_user("pictures-other@example.com", UserRole.EDITOR)

    other = await deck.client.get(
        address, headers={**auth_headers_for(stranger), **known}
    )
    visitor = await deck.visit(address, **known)
    public = await deck.visit(f"{deck.base}/slide-images/pt/slide_1.jpg", **known)

    assert (other.status_code, visitor.status_code, public.status_code) == (
        403,
        401,
        404,
    )


# Scenario: Public pictures stay in shared caches only briefly
async def test_public_pictures_are_shared_briefly(deck: Deck) -> None:
    await deck.publish()
    viewer = (await deck.visit(f"{deck.base}/public")).json()
    slide = viewer["slides_by_language"]["pt"][0]["image_url"]
    feed = (await deck.visit("/api/carousels?public=true")).json()["items"]
    cover = next(each for each in feed if each["id"] == deck.project_id)
    cover_address = cover["design_tokens"]["images"]["hero"]
    assert "?v=" in slide or "&v=" in slide
    assert "/preview/" not in cover_address

    for address in (slide, cover_address, f"{cover_address}&w=640"):
        answer = await deck.visit(address)
        assert answer.status_code == 200, address
        assert answer.headers["cache-control"] == PUBLIC_KEPT, address

    page_picture = f"{deck.base}/images/slide_1.jpg"
    assert (await deck.visit(page_picture)).status_code == 200
    await deck.client.post(
        f"{deck.base}/unpublish", headers=auth_headers_for(deck.owner)
    )
    assert (await deck.visit(page_picture)).status_code == 404


# Scenario: Instagram always gets the newest file
async def test_instagram_gets_the_newest_file(deck: Deck) -> None:
    await deck.publish()
    (address,) = build_public_slide_image_urls(
        SlideImageUrlRequest(
            base_url="http://test",
            project_id=deck.project_id,
            slide_numbers=(1,),
            language="pt",
        )
    )
    assert address.endswith("/slide-images/pt/slide_1.jpg")
    first = await deck.visit(address)
    remade = deck.remake(1)

    second = await deck.visit(address)

    assert first.content != remade
    assert second.content == remade
    assert second.headers["content-type"] == "image/jpeg"
    assert second.headers["cache-control"] == PUBLIC_ASKED


# Scenario: A small copy follows its picture
async def test_a_small_copy_follows_its_picture(deck: Deck) -> None:
    address = f"{(await deck.addresses())[0]}&w=264"
    first = await deck.get(address)
    assert first.headers["content-type"] == "image/webp"
    assert first.headers["cache-control"] == PRIVATE_KEPT
    with Image.open(io.BytesIO(first.content)) as small:
        assert small.size == (264, 330)
    again = await deck.get(address, **{"If-None-Match": first.headers["etag"]})
    assert again.status_code == 304

    deck.remake(1)
    second = await deck.get(f"{(await deck.addresses())[0]}&w=264")

    assert second.content != first.content
    assert second.headers["etag"] != first.headers["etag"]
    assert len(list((deck.folder / SMALL).rglob("*.webp"))) == 1


# Scenario: Other widths are refused
@pytest.mark.parametrize("width", ["265", "0", "-264", "99999", "abc", "", "264.0"])
async def test_other_widths_are_refused(deck: Deck, width: str) -> None:
    answer = await deck.get(f"{deck.base}/preview/images/slide_1.jpg?w={width}")

    assert answer.status_code == 422
    assert answer.json() == {"detail": "picture_width_not_offered"}
    assert answer.headers["cache-control"] == "no-store"
    assert not (deck.folder / SMALL).exists()


# Scenario: A path trick reaches nothing
@pytest.mark.parametrize(
    "path",
    [
        "preview/images/..%2f..%2fsecret.jpg",
        "preview/images/%2e%2e%2fsecret.jpg",
        "preview/images/link.jpg",
        "editor/files/images/%2e%2e/%2e%2e/secret.jpg",
        "editor/files/.small/preview.webp",
        "editor/files/images/link.jpg",
    ],
)
async def test_a_path_trick_reaches_nothing(deck: Deck, path: str) -> None:
    secret = deck.folder.parent / "secret.jpg"
    shutil.copy(deck.folder / "pt" / "slide_1.jpg", secret)
    (deck.folder / "images" / "link.jpg").symlink_to(secret)

    allowed = await deck.get(f"{deck.base}/editor/files/images/slide_1.jpg")
    answer = await deck.get(f"{deck.base}/{path}?w=264")

    assert allowed.status_code == 200
    assert answer.status_code in {404, 422}
    assert not (deck.folder / SMALL).exists()
    assert not (deck.folder.parent / SMALL).exists()


# Scenario: The download list names no small copies
async def test_the_download_list_names_no_small_copies(deck: Deck) -> None:
    before = (await deck.get(f"{deck.base}/download")).json()
    await deck.get(f"{deck.base}/preview/images/slide_1.jpg?w=264")
    assert list((deck.folder / SMALL).rglob("*.webp"))

    assert (await deck.get(f"{deck.base}/download")).json() == before


# Scenario: A small copy follows its picture
async def test_an_older_file_put_back_is_followed(deck: Deck) -> None:
    address = f"{deck.base}/preview/images/slide_1.jpg?w=264"
    first = await deck.get(address)
    deck.remake(1)
    for file in deck.folder.rglob("slide_1.jpg"):
        os.utime(file, (1, 1))

    assert (await deck.get(address)).content != first.content


# Scenario: Small copies go away with their picture
async def test_a_deleted_photo_takes_its_copies_along(
    client: AsyncClient, asset_dirs: Path
) -> None:
    photo = await upload_photo(client)
    address = f"/api/carousels/creator-assets/{photo['id']}/image"
    small = await client.get(f"{address}?w=264")
    assert small.headers["cache-control"] == PRIVATE_KEPT
    assert small.headers["content-type"] == "image/webp"
    copies = asset_dirs / "assets" / SMALL
    assert len(list(copies.iterdir())) == 1

    deleted = await client.delete(address.removesuffix("/image"))

    assert deleted.status_code == 204
    assert not list(copies.iterdir())
    known = {"If-None-Match": small.headers["etag"]}
    assert (await client.get(f"{address}?w=264", headers=known)).status_code == 404


# Scenario: 304 tells a stranger nothing
async def test_a_saved_cover_is_private_to_its_owner(
    client: AsyncClient, asset_dirs: Path
) -> None:
    del asset_dirs
    owner = await create_test_user("covers@example.com", UserRole.EDITOR)
    stranger = await create_test_user("covers-other@example.com", UserRole.EDITOR)
    cover = await save_cover(CoverSeed(owner_id=str(owner.id), color=1))
    address = f"/api/carousels/saved-covers/{cover}/image?w=264"

    first = await client.get(address, headers=auth_headers_for(owner))
    known = {"If-None-Match": first.headers["etag"]}
    again = await client.get(address, headers={**auth_headers_for(owner), **known})
    other = await client.get(address, headers={**auth_headers_for(stranger), **known})

    assert first.headers["cache-control"] == PRIVATE_KEPT
    assert (first.status_code, again.status_code, other.status_code) == (200, 304, 404)
