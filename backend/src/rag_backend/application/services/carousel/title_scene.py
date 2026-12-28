"""The scene of a picture nobody described: only the title of its slide is known."""

from __future__ import annotations

from uuid import UUID

from rag_backend.application.services.carousel_template.prompts import (
    image_style_text,
)
from rag_backend.domain.constants.image_style_prompts import PHOTO_MOMENT_PROMPT

_TITLE_SCENE = "Editorial illustration for carousel slide: "


def title_scene(heading: str) -> str:
    """The scene stored for a slide without a description of its own."""
    return f"{_TITLE_SCENE}{heading}"


def photo_scene(scene: str, slide_number: int, carousel: UUID) -> str:
    """``scene`` as a photograph; one made of a title becomes a moment to photograph.

    The kind of picture follows the slide's number, so that a carousel does not show
    the same person at the same desk on every slide. Each carousel starts at another
    kind, always the same one for it, so that two carousels do not look alike either.
    """
    if not scene.startswith(_TITLE_SCENE):
        return scene
    title = scene.removeprefix(_TITLE_SCENE)
    return image_style_text(
        PHOTO_MOMENT_PROMPT, {"title": title, "number": slide_number + carousel.int}
    )


__all__ = ["photo_scene", "title_scene"]
