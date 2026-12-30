"""The texts a reader sees on the slides a design family draws."""

from __future__ import annotations

from collections.abc import Sequence

from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.etiqueta.deck import (
    DrawnText,
)
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
)
from rag_backend.application.services.carousel_template.families.reading import (
    family_slides,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.slide_additions import ADDED_KEY, added_words


def _words(slide: FamilySlide, added: Sequence[str]) -> DrawnText:
    points = [
        text for each in slide.points for text in (each.title, each.body, each.detail)
    ]
    quoted = [slide.quote.words, slide.quote.author] if slide.quote else []
    texts = (slide.heading, slide.extra, slide.body, *points, *quoted, *added)
    return DrawnText(tuple(text for text in texts if text), len(slide.points))


def family_words(
    project: CarouselProject, slides: Sequence[SlideDict], language: str
) -> dict[int, DrawnText]:
    """Slide number to its texts, without its source, notice and signature."""
    read = family_slides(project, slides, language)
    return {
        int(slide["number"]): _words(each, added_words(slide.get(ADDED_KEY)))
        for slide, each in zip(slides, read, strict=True)
    }


__all__ = ["family_words"]
