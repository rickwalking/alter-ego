"""Whether the edited texts fit and can be read where the final files draw them."""

from __future__ import annotations

import asyncio
from collections.abc import Collection, Sequence

from rag_backend.api.routes.carousels.slide_editor_support import OpenEditor
from rag_backend.domain.models.slide_look import look_of
from rag_backend.modules.slide_editor.public import (
    CODE_TEXT_TOO_LARGE,
    CODE_TEXT_UNREADABLE,
    SlideIssue,
    SlideWork,
    changed_slides,
    overflowing,
    unreadable,
)

_MSG_TOO_LARGE = "The text does not fit its place on the slide."
_MSG_UNREADABLE = "A text is too close to the colour behind it."


async def unfit_texts(
    editor: OpenEditor, slides: Sequence[SlideWork], among: Collection[int]
) -> list[SlideIssue]:
    """The slides ``among`` these with a text that does not fit or cannot be read."""
    if not among:
        return []
    for language in editor.deck.languages:
        page = await asyncio.to_thread(editor.painter.final_page, slides, language)
        found = await overflowing(editor.deck, page) & frozenset(among)
        if found:
            return [
                SlideIssue(CODE_TEXT_TOO_LARGE, _MSG_TOO_LARGE, index, language)
                for index in sorted(found)
            ]
        found = await unreadable_texts(editor, slides, (language, among))
        if found:
            return found
    return []


async def unreadable_texts(
    editor: OpenEditor,
    slides: Sequence[SlideWork],
    where: tuple[str, Collection[int]],
) -> list[SlideIssue]:
    """The slides of ``where``, a language and numbers, whose look hides a text.

    A slide whose colours nobody changed is as the template made it: not looked at.
    """
    language, among = where
    styled = frozenset(
        slide.index
        for slide in slides
        if slide.index in among
        and (look := look_of(slide.look)) is not None
        and look.recolors
    )
    if not styled:
        return []
    page = await asyncio.to_thread(editor.painter.final_page, slides, language)
    return [
        SlideIssue(CODE_TEXT_UNREADABLE, _MSG_UNREADABLE, index, language)
        for index in sorted(await unreadable(editor.deck, page, styled))
    ]


def worked_on(editor: OpenEditor, slides: Sequence[SlideWork]) -> frozenset[int]:
    """The slides with a changed text, size or look: the others are as made."""
    sized = {slide.index for slide in slides if slide.sizes or slide.look}
    return changed_slides(editor.deck.current.slides, slides) | sized


__all__ = ["unfit_texts", "unreadable_texts", "worked_on"]
