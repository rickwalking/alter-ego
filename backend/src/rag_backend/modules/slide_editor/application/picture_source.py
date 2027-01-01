"""The picture a slide shows now: whether we drew it, and what it shows.

Only a picture drawn for this carousel is ever changed. A photo somebody sent stays what
it is, and never leaves to be redrawn.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
    would_show_picture,
)
from rag_backend.application.services.carousel.picture_wishes import (
    direction_of,
    joined,
    wishes_of,
)
from rag_backend.application.services.carousel.types import unpack_extras
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_SLIDE_DRAFTS,
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.models.slide_look import CHOSEN_PICTURES_DIR
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.application.pictures import (
    carousel_pictures,
    drawn_picture,
    picture_file,
)
from rag_backend.modules.slide_editor.constants import (
    CODE_DRAWS_ITS_OWN,
    CODE_WAITING_FOR_PICTURES,
)
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    SlideWork,
)
from rag_backend.modules.slide_editor.domain.picture_request import (
    PictureRequest,
    SlideWish,
)

_SLIDE_PICTURE = "slide_{index}.jpg"
_COVER = 1
_SCENE = "image_prompt"


@dataclass(frozen=True)
class ShownPicture:
    """What the slide shows; ``source`` only when it was drawn for this carousel."""

    source: str | None
    scene: str
    style: str


def _by(picture: str, known: Sequence[PictureRequest]) -> PictureRequest | None:
    return next((each for each in known if each.picture == picture), None)


def _planned(deck: EditorDeck, index: int) -> str:
    """What the slide's own picture was planned to show, with what was asked of it."""
    raw = deck.source.state.get(STATE_FIELD_SLIDE_DRAFTS)
    items = raw if isinstance(raw, list) else []
    drafts = [each for each in items if isinstance(each, Mapping)]
    planned = [
        *(d.get(_SCENE) for d in drafts if d.get(STATE_FIELD_SLIDE_INDEX) == index),
        *(
            unpack_extras(row).image_prompt
            for row in deck.source.rows
            if row.slide_number == index
        ),
    ]
    scene = next((str(each) for each in planned if each), "")
    asked = wishes_of(deck.project.custom_visual_details).get(index)
    return joined(scene, asked)


def shown_picture(
    deck: EditorDeck, slide: tuple[int, str | None], known: Sequence[PictureRequest]
) -> ShownPicture:
    """What slide ``slide`` shows: its number and the picture chosen for it, if any."""
    (index, chosen), project = slide, deck.project
    if chosen is None:
        own = _SLIDE_PICTURE.format(index=index)
        covered = index == _COVER and project.slide_cover is not None
        there = not covered and picture_file(project, own) is not None
        source = own if there else None
        return ShownPicture(source, _planned(deck, index), project.image_style)
    asked = _by(chosen, known)
    place = f"{CHOSEN_PICTURES_DIR}/{chosen}"
    if asked is not None:
        there = picture_file(project, place) is not None
        source = place if there else None
        return ShownPicture(source, asked.scene, asked.style)
    drawn = drawn_picture(project, chosen)
    scene = _planned(deck, index) if drawn else ""
    return ShownPicture(drawn, scene, project.image_style)


def refuse_without_pictures(deck: EditorDeck) -> None:
    """Refuse when the slides have no pictures yet, or never show one.

    Finished slides may ask for a picture also when every one of theirs is gone.
    """
    project = deck.project
    if artwork_slide_numbers(project) == frozenset():
        raise EditorRefusalError(CODE_DRAWS_ITS_OWN)
    if not deck.finished and not carousel_pictures(project, all_of_them=False):
        raise EditorRefusalError(CODE_WAITING_FOR_PICTURES)


def refuse_without_place(deck: EditorDeck, slide: SlideWork) -> None:
    """Refuse a picture for a slide of a list or the last one, which would not show it.

    Only the company's own template has such slides.
    """
    shown = (e for e in deck.slide_data([slide]) if e.slide_number == slide.index)
    if not all(would_show_picture(deck.project, each) for each in shown):
        raise EditorRefusalError(CODE_DRAWS_ITS_OWN)


def slide_wish(deck: EditorDeck, slide: SlideWork, asked: PictureRequest) -> SlideWish:
    """The wish of ``asked`` with everything there is to know about its slide."""
    texts = next(iter(slide.texts.values()), {})
    return SlideWish(
        wish=asked.wish,
        texts=tuple(text for text in texts.values() if text),
        shows=asked.scene,
        direction=" ".join(direction_of(deck.project.custom_visual_details)),
        can_change=asked.source is not None,
        style=asked.style,
    )


__all__ = [
    "ShownPicture",
    "refuse_without_pictures",
    "refuse_without_place",
    "shown_picture",
    "slide_wish",
]
