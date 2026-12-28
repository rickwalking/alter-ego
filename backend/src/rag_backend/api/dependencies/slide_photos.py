"""Composition edge of the photos of real people and places."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.modules.slide_editor.public import CommonsPhotos, PhotoLibrary


def get_photo_library() -> PhotoLibrary:
    """Wikimedia Commons, which asks who calls: the address of this installation."""
    return CommonsPhotos(get_settings().carousel_public_base_url)


PhotoLibraryDep = Annotated[PhotoLibrary, Depends(get_photo_library)]

__all__ = ["PhotoLibraryDep", "get_photo_library"]
