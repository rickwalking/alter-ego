"""Small copies: made once, made again, bounded, and gone with their picture.

Gherkin: tests/features/picture_caching_ae0770.feature
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

import pytest
from PIL import Image

from rag_backend.application.services.asset_cdn_service import AssetCdnService
from rag_backend.application.services.blog.blog_image_store import BlogImageStore
from rag_backend.application.services.pictures import small as small_module
from rag_backend.application.services.pictures.small import (
    forget_small,
    small_picture,
)
from rag_backend.application.services.pictures.version import (
    picture_version,
    with_version,
)

pytestmark = pytest.mark.unit

WIDTH = 264
ASKED_AT_ONCE = 8


def _picture(folder: Path, name: str = "pt/slide_1.jpg", mode: str = "RGB") -> Path:
    file = folder / name
    file.parent.mkdir(parents=True, exist_ok=True)
    Image.new(mode, (1080, 1350)).save(file)
    return file


# Scenario: A small copy is made once
def test_asked_for_at_once_it_is_made_once(tmp_path: Path) -> None:
    file = _picture(tmp_path)
    ready = Barrier(ASKED_AT_ONCE)

    def _ask(_number: int) -> Path | None:
        ready.wait()
        return small_picture(file, tmp_path, WIDTH)

    with (
        patch.object(small_module, "_make", wraps=small_module._make) as made,
        ThreadPoolExecutor(ASKED_AT_ONCE) as people,
    ):
        got = list(people.map(_ask, range(ASKED_AT_ONCE)))

    assert made.call_count == 1
    assert set(got) == {tmp_path / ".small" / "pt" / "slide_1.jpg.264.webp"}
    with Image.open(got[0] or "") as copy:
        assert (copy.format, copy.size) == ("WEBP", (264, 330))


# Scenario: A small copy follows its picture
def test_it_is_made_again_for_any_other_time(tmp_path: Path) -> None:
    file = _picture(tmp_path)
    place = small_picture(file, tmp_path, WIDTH)
    assert place is not None
    Image.new("RGB", (500, 500), "blue").save(file)
    os.utime(file, (5, 5))

    assert small_picture(file, tmp_path, WIDTH) == place
    with Image.open(place) as copy:
        assert copy.size == (264, 264)
    assert [each for each in tmp_path.rglob("*") if ".webp" in each.name] == [place]


@pytest.mark.parametrize(
    ("name", "mode"), [("a.png", "RGBA"), ("b.png", "P"), ("c.jpg", "CMYK")]
)
def test_every_kind_of_picture_gets_a_copy(
    tmp_path: Path, name: str, mode: str
) -> None:
    assert small_picture(_picture(tmp_path, name, mode), tmp_path, WIDTH)


# Scenario: Other widths are refused
def test_no_other_width_is_made(tmp_path: Path) -> None:
    assert small_picture(_picture(tmp_path), tmp_path, WIDTH + 1) is None
    assert not (tmp_path / ".small").exists()


# Scenario: A path trick reaches nothing
def test_a_picture_from_elsewhere_gets_no_copy(tmp_path: Path) -> None:
    folder = tmp_path / "carousel"
    folder.mkdir()
    outside = _picture(tmp_path, "secret.jpg")
    link = folder / "link.jpg"
    link.symlink_to(outside)

    assert small_picture(outside, folder, WIDTH) is None
    assert small_picture(link, folder, WIDTH) is None
    forget_small(outside, folder)
    assert outside.is_file()


# Scenario: A picture that cannot be made small is sent as it is
def test_no_copy_of_what_is_no_picture_or_without_room(tmp_path: Path) -> None:
    text = tmp_path / "text.jpg"
    text.write_text("no picture")
    assert small_picture(text, tmp_path, WIDTH) is None

    file = _picture(tmp_path)
    with patch.object(Path, "replace", side_effect=OSError("no space left")):
        assert small_picture(file, tmp_path, WIDTH) is None
    assert not [each for each in (tmp_path / ".small").rglob("*") if each.is_file()]


# Scenario: Small copies go away with their picture
def test_a_deleted_blog_picture_takes_its_copies_along(tmp_path: Path) -> None:
    store = BlogImageStore(tmp_path, AssetCdnService(cdn_base_url="", enabled=False))
    kept, old, removed = (
        _picture(tmp_path, f"post/{name}.png") for name in ("kept", "old", "removed")
    )
    for file in (kept, old, removed):
        assert small_picture(file, file.parent, WIDTH)
        os.utime(file, (5, 5))

    store.delete("post", removed.name)
    store.prune("post", {kept.name})

    copies = [each.name for each in (tmp_path / "post" / ".small").iterdir()]
    assert copies == ["kept.png.264.webp"]


def test_a_missing_file_has_no_version(tmp_path: Path) -> None:
    assert picture_version(None) is None
    assert picture_version(tmp_path / "gone.jpg") is None
    assert with_version("/a.jpg", tmp_path / "gone.jpg") == "/a.jpg"
