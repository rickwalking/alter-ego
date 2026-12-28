"""Which file each picture address of a carousel shows, and the version it has now.

The routes and the addresses use the same functions, so a version in an address is
always that of the file the route sends.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

from rag_backend.application.services.carousel.artifact_path_resolver import (
    resolve_shared_images_dir,
    resolve_slide_image_path,
)
from rag_backend.application.services.carousel.artifact_path_safety import (
    resolve_confined_slide_image,
)
from rag_backend.application.services.pictures.version import (
    picture_version,
    with_version,
)
from rag_backend.domain.constants import (
    HD_SUBDIR_NAME,
    LANGUAGE_EN,
    LANGUAGE_PT,
    SHARED_IMAGES_DIR_NAME,
)
from rag_backend.domain.models import CarouselProject

_ADDRESS = re.compile(
    r"/api/carousels/(?P<project>[^/?]+)/"
    r"(?P<route>preview/images|images|slide-images/(?P<folder>pt|en))/"
    r"(?P<file>[a-zA-Z0-9_\-.]+)(?:\?(?P<query>.*))?"
)
_LANGUAGE_QUERY = re.compile(r"(?:^|&)lang=(pt|en)(?:&|$)")
_ROUTE_PREVIEW = "preview/images"
_ROUTE_PUBLIC = "images"
_IMAGES = "images"
_HERO = "hero"
_LISTS = ("slides", "rendered_slides_pt", "rendered_slides_en")
_SLIDE_FILES = "slide_*.jpg"

_Finder = Callable[[CarouselProject, str, str], Path | None]


def preview_picture(project: CarouselProject, language: str, name: str) -> Path | None:
    """The studio's picture: the finished slide, HD first, else the artwork."""
    if not project.output_dir:
        return None
    root = Path(project.output_dir)
    for folder in (
        root / language / HD_SUBDIR_NAME,
        root / language,
        root / SHARED_IMAGES_DIR_NAME,
    ):
        if found := resolve_confined_slide_image(folder, name):
            return found
    return None


def public_picture(project: CarouselProject, language: str, name: str) -> Path | None:
    """A picture of a public page: the artwork, else the finished slide."""
    images = resolve_shared_images_dir(project)
    found = resolve_confined_slide_image(images, name) if images else None
    return found or resolve_slide_image_path(project, language, name)


def slide_picture(project: CarouselProject, language: str, name: str) -> Path | None:
    """The finished slide of the present files, else of the first ones."""
    if not project.output_dir:
        return None
    return resolve_slide_image_path(
        project, language, name
    ) or resolve_confined_slide_image(Path(project.output_dir) / language, name)


_FINDERS: dict[str, _Finder] = {
    _ROUTE_PREVIEW: preview_picture,
    _ROUTE_PUBLIC: public_picture,
}


def versioned_address(project: CarouselProject, address: object) -> object:
    """A picture address of this carousel with its present version; others as is."""
    found = _ADDRESS.fullmatch(address) if isinstance(address, str) else None
    if found is None or found["project"] != str(project.id):
        return address
    asked = _LANGUAGE_QUERY.search(found["query"] or "")
    language = found["folder"] or (asked[1] if asked else LANGUAGE_PT)
    finder = _FINDERS.get(found["route"], slide_picture)
    plain = str(address).partition("?")[0]
    if asked:
        plain = f"{plain}?lang={asked[1]}"
    return with_version(plain, finder(project, language, found["file"]))


def with_picture_versions(
    project: CarouselProject,
    tokens: dict[str, object],
    *,
    covers_only: bool = False,
) -> dict[str, object]:
    """The design tokens with a version in every picture address.

    With ``covers_only`` only the first of each list gets one: a card shows no other.
    For an answer only; a stored version would be an old one soon.
    """
    stored = tokens.get(_IMAGES)
    if not isinstance(stored, dict) or not project.output_dir:
        return tokens
    images = dict(stored)
    if _HERO in images:
        images[_HERO] = versioned_address(project, images[_HERO])
    for key in _LISTS:
        listed = images.get(key)
        if isinstance(listed, list):
            count = 1 if covers_only else len(listed)
            named = [versioned_address(project, each) for each in listed[:count]]
            images[key] = [*named, *listed[count:]]
    return {**tokens, _IMAGES: images}


def studio_picture_versions(project: CarouselProject) -> dict[str, dict[str, str]]:
    """The version of each slide's picture in the studio, by language and file name."""
    if not project.output_dir:
        return {}
    root = Path(project.output_dir)
    folders = (SHARED_IMAGES_DIR_NAME, LANGUAGE_PT, LANGUAGE_EN)
    names = {
        file.name for folder in folders for file in (root / folder).glob(_SLIDE_FILES)
    }
    return {
        language: {
            name: version
            for name in sorted(names)
            if (version := picture_version(preview_picture(project, language, name)))
        }
        for language in (LANGUAGE_PT, LANGUAGE_EN)
    }


__all__ = [
    "preview_picture",
    "public_picture",
    "slide_picture",
    "studio_picture_versions",
    "versioned_address",
    "with_picture_versions",
]
