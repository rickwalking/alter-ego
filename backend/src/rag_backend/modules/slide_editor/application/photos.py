"""Find a photo of a real person or place that may be used, and fetch it."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Protocol

from rag_backend.domain.constants.creator_asset import (
    CREATOR_ASSET_JPEG_MAGIC,
    CREATOR_ASSET_MIME_JPEG,
    CREATOR_ASSET_MIME_PNG,
    CREATOR_ASSET_MIME_WEBP,
    CREATOR_ASSET_PNG_MAGIC,
    CREATOR_ASSET_RIFF_MAGIC,
)
from rag_backend.modules.slide_editor.constants import CODE_PHOTO_NOT_FREE
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo import Photo
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords

_TYPES = {
    CREATOR_ASSET_JPEG_MAGIC: CREATOR_ASSET_MIME_JPEG,
    CREATOR_ASSET_PNG_MAGIC: CREATOR_ASSET_MIME_PNG,
    CREATOR_ASSET_RIFF_MAGIC: CREATOR_ASSET_MIME_WEBP,
}
_SLIDE = (1080, 1350)
_USUAL_WIDTH, _WIDE_WIDTH = 1920, 3840
"""The widths a library has ready; a wide photo is cut at its sides."""


@dataclass(frozen=True)
class FoundPhotos:
    """Photos that may be used; ``next_offset`` asks for more, None at the end."""

    photos: Sequence[Photo]
    next_offset: int | None


class PhotoLibrary(Protocol):
    """A library of photos with a licence each."""

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        """The photos found for ``words``, each with a small one to look at."""
        ...

    async def photo(self, title: str, width: int) -> Photo | None:
        """One photo about ``width`` wide; None when it may not be used."""
        ...

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        ...


async def fetch_photo(library: PhotoLibrary, title: str) -> tuple[Photo, bytes]:
    """The photo ``title`` in a size for a slide, under its licence of now.

    What a page says about the photo counts for nothing: the library is asked again.
    """
    usual = await library.photo(title, _USUAL_WIDTH)
    if usual is None:
        raise EditorRefusalError(CODE_PHOTO_NOT_FREE)
    tries = [usual]
    if _is_wide(usual):
        tries.insert(0, await library.photo(title, _WIDE_WIDTH) or usual)
    for photo in tries:
        content = await library.content(photo)
        if content is not None:
            return _as_it_came(photo, content), content
    raise EditorRefusalError(CODE_PHOTO_NOT_FREE)


def _as_it_came(photo: Photo, content: bytes) -> Photo:
    """The photo with the type its file has; some addresses end otherwise."""
    kinds = (kind for start, kind in _TYPES.items() if content.startswith(start))
    kind = next(kinds, photo.file.mime)
    return replace(photo, file=replace(photo.file, mime=kind))


def _is_wide(photo: Photo) -> bool:
    (width, height), (slide_width, slide_height) = photo.file.size, _SLIDE
    return width * slide_height > height * slide_width


__all__ = ["FoundPhotos", "PhotoLibrary", "fetch_photo"]
