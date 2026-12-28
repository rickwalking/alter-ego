"""Where the prompts of the picture styles are, see ``agents/prompts/image_style``."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from rag_backend.domain.constants.carousel import (
    IMAGE_STYLE_CINEMATIC,
    IMAGE_STYLE_COMIC_NEON,
    IMAGE_STYLE_FLAT_EDITORIAL,
    IMAGE_STYLE_HYPERREAL,
    IMAGE_STYLE_NEO_ANIME,
    IMAGE_STYLE_PHOTO_EDITORIAL,
    IMAGE_STYLE_POV_EDITORIAL,
)

IMAGE_STYLE_PROMPT_DOMAIN: Final[str] = "image_style"
IMAGE_STYLE_PROMPT_VERSION: Final[str] = "v1"
STYLE_NAMES: Final[Mapping[str, str]] = {
    IMAGE_STYLE_COMIC_NEON: "Comic Neon",
    IMAGE_STYLE_CINEMATIC: "Cinematic Photoreal",
    IMAGE_STYLE_HYPERREAL: "Hyperreal Graphic Novel",
    IMAGE_STYLE_NEO_ANIME: "Neo-Anime",
    IMAGE_STYLE_FLAT_EDITORIAL: "Flat Editorial",
    IMAGE_STYLE_POV_EDITORIAL: "Foto + Editorial (POV)",
    IMAGE_STYLE_PHOTO_EDITORIAL: "Fotografia editorial",
}
"""What the page calls each style, for the one who draws and talks about them."""

PHOTO_EDITORIAL_PROMPT: Final[str] = "photo_editorial"
PHOTO_MOMENT_PROMPT: Final[str] = "photo_moment"

__all__ = [
    "IMAGE_STYLE_PROMPT_DOMAIN",
    "IMAGE_STYLE_PROMPT_VERSION",
    "PHOTO_EDITORIAL_PROMPT",
    "PHOTO_MOMENT_PROMPT",
    "STYLE_NAMES",
]
