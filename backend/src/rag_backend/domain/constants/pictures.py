"""How pictures are addressed, kept by browsers and made small."""

from typing import Final

PICTURE_VERSION_QUERY: Final = "v"
PICTURE_WIDTH_QUERY: Final = "w"

SMALL_PICTURE_WIDTHS: Final = (264, 640)
"""The only widths a small version is made in: a thumbnail, and a card of a list."""
SMALL_PICTURES_DIR: Final = ".small"
SMALL_PICTURE_SUFFIX: Final = ".webp"
SMALL_PICTURE_FORMAT: Final = "WEBP"
SMALL_PICTURE_QUALITY: Final = 80
SMALL_PICTURE_MEDIA_TYPE: Final = "image/webp"

CACHE_PRIVATE_KEPT: Final = "private, max-age=31536000, immutable"
CACHE_PRIVATE_ASKED: Final = "private, no-cache"
CACHE_PUBLIC_KEPT: Final = "public, max-age=604800, s-maxage=300, immutable"
"""A visitor's browser keeps it for a week, a cache many people share for 5 minutes."""
CACHE_PUBLIC_ASKED: Final = "public, no-cache"

ERR_PICTURE_WIDTH: Final = "picture_width_not_offered"

__all__ = [
    "CACHE_PRIVATE_ASKED",
    "CACHE_PRIVATE_KEPT",
    "CACHE_PUBLIC_ASKED",
    "CACHE_PUBLIC_KEPT",
    "ERR_PICTURE_WIDTH",
    "PICTURE_VERSION_QUERY",
    "PICTURE_WIDTH_QUERY",
    "SMALL_PICTURES_DIR",
    "SMALL_PICTURE_FORMAT",
    "SMALL_PICTURE_MEDIA_TYPE",
    "SMALL_PICTURE_QUALITY",
    "SMALL_PICTURE_SUFFIX",
    "SMALL_PICTURE_WIDTHS",
]
